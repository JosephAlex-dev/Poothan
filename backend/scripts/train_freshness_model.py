import os
import time
import json
import random
import numpy as np
import pandas as pd
from PIL import Image

import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import Dataset, DataLoader
from torchvision import models, transforms
from torchvision.models import MobileNet_V3_Large_Weights

from sklearn.metrics import accuracy_score, precision_recall_fscore_support, classification_report, confusion_matrix
import matplotlib.pyplot as plt
import seaborn as sns

# Config
SEED = 42
BATCH_SIZE = 16
NUM_WORKERS = 2
EPOCHS = 15
LR = 1e-3
WEIGHT_DECAY = 1e-4
IMG_SIZE = 224

# Class Mapping exactly as requested
CLASS_MAP = {"fresh": 0, "semi_fresh": 1, "rotten": 2}
INV_CLASS_MAP = {v: k for k, v in CLASS_MAP.items()}

# Paths
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "datasets", "processed", "dataset1")
MODELS_DIR = os.path.join(BASE_DIR, "models")
REPORTS_DIR = os.path.join(BASE_DIR, "ml_reports")
META_PATH = os.path.join(BASE_DIR, "datasets", "manifests", "dataset1_manifest.csv")

def set_seed(seed):
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed(seed)
        torch.cuda.manual_seed_all(seed)
        torch.backends.cudnn.deterministic = True
        torch.backends.cudnn.benchmark = False

class PoothanDataset(Dataset):
    def __init__(self, df, root_dir, transform=None):
        self.df = df
        self.root_dir = root_dir
        self.transform = transform

    def __len__(self):
        return len(self.df)

    def __getitem__(self, idx):
        row = self.df.iloc[idx]
        img_path = os.path.join(self.root_dir, row['image_path'])
        
        # Load image
        try:
            image = Image.open(img_path).convert("RGB")
        except:
            # Fallback for corrupt edge cases
            image = Image.new("RGB", (IMG_SIZE, IMG_SIZE))
            
        label = CLASS_MAP[row['freshness_label']]
        
        if self.transform:
            image = self.transform(image)
            
        return image, label, img_path

def get_transforms():
    train_transform = transforms.Compose([
        transforms.RandomResizedCrop(IMG_SIZE, scale=(0.8, 1.0)),
        transforms.RandomHorizontalFlip(),
        transforms.RandomRotation(15),
        transforms.ColorJitter(brightness=0.1, contrast=0.1, saturation=0.1),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225])
    ])
    
    val_test_transform = transforms.Compose([
        transforms.Resize(256),
        transforms.CenterCrop(IMG_SIZE),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225])
    ])
    return train_transform, val_test_transform

def plot_curves(history, out_path):
    epochs = range(1, len(history['train_loss']) + 1)
    
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 5))
    
    # Loss
    ax1.plot(epochs, history['train_loss'], label='Train Loss')
    ax1.plot(epochs, history['val_loss'], label='Val Loss')
    ax1.set_title('Loss vs Epoch')
    ax1.set_xlabel('Epoch')
    ax1.set_ylabel('Loss')
    ax1.legend()
    
    # Accuracy
    ax2.plot(epochs, history['train_acc'], label='Train Acc')
    ax2.plot(epochs, history['val_acc'], label='Val Acc')
    ax2.set_title('Accuracy vs Epoch')
    ax2.set_xlabel('Epoch')
    ax2.set_ylabel('Accuracy')
    ax2.legend()
    
    plt.tight_layout()
    plt.savefig(out_path)
    plt.close()

def plot_confusion_matrix(y_true, y_pred, out_path):
    cm = confusion_matrix(y_true, y_pred, labels=[0, 1, 2])
    plt.figure(figsize=(8, 6))
    sns.heatmap(cm, annot=True, fmt='d', cmap='Blues', xticklabels=['Fresh', 'Semi-fresh', 'Rotten'], yticklabels=['Fresh', 'Semi-fresh', 'Rotten'])
    plt.xlabel('Predicted')
    plt.ylabel('Actual')
    plt.title('Confusion Matrix (Raw Counts)')
    plt.tight_layout()
    plt.savefig(out_path)
    plt.close()

def main():
    set_seed(SEED)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"Using device: {device}")
    
    # Load Metadata
    df = pd.read_csv(META_PATH)
    train_df = df[df['split'] == 'train']
    val_df = df[df['split'] == 'validation']
    test_df = df[df['split'] == 'test']
    
    train_transform, val_test_transform = get_transforms()
    
    train_ds = PoothanDataset(train_df, DATA_DIR, transform=train_transform)
    val_ds = PoothanDataset(val_df, DATA_DIR, transform=val_test_transform)
    test_ds = PoothanDataset(test_df, DATA_DIR, transform=val_test_transform)
    
    train_loader = DataLoader(train_ds, batch_size=BATCH_SIZE, shuffle=True, num_workers=NUM_WORKERS, pin_memory=True)
    val_loader = DataLoader(val_ds, batch_size=BATCH_SIZE, shuffle=False, num_workers=NUM_WORKERS, pin_memory=True)
    test_loader = DataLoader(test_ds, batch_size=BATCH_SIZE, shuffle=False, num_workers=NUM_WORKERS, pin_memory=True)
    
    # Model
    model = models.mobilenet_v3_large(weights=MobileNet_V3_Large_Weights.IMAGENET1K_V1)
    
    # Stage 1 strategy: modify classifier
    in_features = model.classifier[3].in_features
    model.classifier[3] = nn.Linear(in_features, 3)
    model = model.to(device)
    
    criterion = nn.CrossEntropyLoss()
    optimizer = optim.AdamW(model.parameters(), lr=LR, weight_decay=WEIGHT_DECAY)
    scheduler = optim.lr_scheduler.ReduceLROnPlateau(optimizer, mode='max', factor=0.1, patience=3, verbose=True)
    scaler = torch.amp.GradScaler('cuda') if torch.cuda.is_available() else None
    
    history = {'train_loss': [], 'train_acc': [], 'val_loss': [], 'val_acc': [], 'lr': []}
    best_val_acc = 0.0
    best_val_loss = float('inf')
    best_epoch = 0
    
    start_time = time.time()
    
    for epoch in range(1, EPOCHS + 1):
        # TRAIN
        model.train()
        train_loss, train_correct, train_total = 0.0, 0, 0
        
        for inputs, targets, _ in train_loader:
            inputs, targets = inputs.to(device), targets.to(device)
            optimizer.zero_grad()
            
            if scaler:
                with torch.amp.autocast('cuda'):
                    outputs = model(inputs)
                    loss = criterion(outputs, targets)
                scaler.scale(loss).backward()
                scaler.step(optimizer)
                scaler.update()
            else:
                outputs = model(inputs)
                loss = criterion(outputs, targets)
                loss.backward()
                optimizer.step()
                
            train_loss += loss.item() * inputs.size(0)
            _, predicted = outputs.max(1)
            train_total += targets.size(0)
            train_correct += predicted.eq(targets).sum().item()
            
        epoch_train_loss = train_loss / train_total
        epoch_train_acc = train_correct / train_total
        
        # VAL
        model.eval()
        val_loss, val_correct, val_total = 0.0, 0, 0
        with torch.no_grad():
            for inputs, targets, _ in val_loader:
                inputs, targets = inputs.to(device), targets.to(device)
                
                if scaler:
                    with torch.amp.autocast('cuda'):
                        outputs = model(inputs)
                        loss = criterion(outputs, targets)
                else:
                    outputs = model(inputs)
                    loss = criterion(outputs, targets)
                    
                val_loss += loss.item() * inputs.size(0)
                _, predicted = outputs.max(1)
                val_total += targets.size(0)
                val_correct += predicted.eq(targets).sum().item()
                
        epoch_val_loss = val_loss / val_total
        epoch_val_acc = val_correct / val_total
        current_lr = optimizer.param_groups[0]['lr']
        
        history['train_loss'].append(epoch_train_loss)
        history['train_acc'].append(epoch_train_acc)
        history['val_loss'].append(epoch_val_loss)
        history['val_acc'].append(epoch_val_acc)
        history['lr'].append(current_lr)
        
        scheduler.step(epoch_val_acc)
        
        print(f"Epoch {epoch}/{EPOCHS} | Train Loss: {epoch_train_loss:.4f} Acc: {epoch_train_acc:.4f} | Val Loss: {epoch_val_loss:.4f} Acc: {epoch_val_acc:.4f} | LR: {current_lr}")
        
        # Save Best
        if epoch_val_acc > best_val_acc:
            best_val_acc = epoch_val_acc
            best_val_loss = epoch_val_loss
            best_epoch = epoch
            
            torch.save({
                'epoch': epoch,
                'model_state_dict': model.state_dict(),
                'optimizer_state_dict': optimizer.state_dict(),
                'val_acc': best_val_acc,
                'class_mapping': CLASS_MAP,
                'model_architecture': 'mobilenet_v3_large',
                'img_size': IMG_SIZE,
                'seed': SEED
            }, os.path.join(MODELS_DIR, "poothan_freshness_mobilenetv3_best.pth"))
            
    training_time = time.time() - start_time
    
    # Save Final
    torch.save({
        'epoch': EPOCHS,
        'model_state_dict': model.state_dict(),
        'optimizer_state_dict': optimizer.state_dict(),
        'val_acc': epoch_val_acc,
        'class_mapping': CLASS_MAP,
        'model_architecture': 'mobilenet_v3_large',
        'img_size': IMG_SIZE,
        'seed': SEED
    }, os.path.join(MODELS_DIR, "poothan_freshness_mobilenetv3_final.pth"))

    # Save History CSV
    pd.DataFrame(history).to_csv(os.path.join(REPORTS_DIR, "training_history.csv"), index_label='epoch')
    plot_curves(history, os.path.join(REPORTS_DIR, "training_curves.png"))
    
    # ==========================
    # TEST EVALUATION
    # ==========================
    print("Evaluating Best Model on Test Set...")
    checkpoint = torch.load(os.path.join(MODELS_DIR, "poothan_freshness_mobilenetv3_best.pth"), weights_only=True)
    model.load_state_dict(checkpoint['model_state_dict'])
    model.eval()
    
    y_true = []
    y_pred = []
    y_probs = []
    sample_preds = []
    
    with torch.no_grad():
        for i, (inputs, targets, paths) in enumerate(test_loader):
            inputs, targets = inputs.to(device), targets.to(device)
            if scaler:
                with torch.amp.autocast('cuda'):
                    outputs = model(inputs)
            else:
                outputs = model(inputs)
                
            probs = torch.softmax(outputs, dim=1)
            _, predicted = outputs.max(1)
            
            y_true.extend(targets.cpu().numpy())
            y_pred.extend(predicted.cpu().numpy())
            y_probs.extend(probs.cpu().numpy())
            
            # Save a few samples
            if i == 0:
                for j in range(min(5, len(paths))):
                    sample_preds.append({
                        "filename": os.path.basename(paths[j]),
                        "predicted_class": INV_CLASS_MAP[predicted[j].item()],
                        "probabilities": {
                            "Fresh": float(probs[j][0]),
                            "Semi-fresh": float(probs[j][1]),
                            "Rotten": float(probs[j][2])
                        }
                    })

    acc = accuracy_score(y_true, y_pred)
    mac_p, mac_r, mac_f1, _ = precision_recall_fscore_support(y_true, y_pred, average='macro', zero_division=0)
    w_p, w_r, w_f1, _ = precision_recall_fscore_support(y_true, y_pred, average='weighted', zero_division=0)
    per_class_p, per_class_r, per_class_f1, per_class_supp = precision_recall_fscore_support(y_true, y_pred, labels=[0, 1, 2], zero_division=0)
    
    # Save Confusion Matrix
    plot_confusion_matrix(y_true, y_pred, os.path.join(REPORTS_DIR, "confusion_matrix.png"))
    
    # Save Test Results JSON
    test_res = {
        "accuracy": acc,
        "macro_precision": mac_p,
        "macro_recall": mac_r,
        "macro_f1": mac_f1,
        "weighted_precision": w_p,
        "weighted_recall": w_r,
        "weighted_f1": w_f1,
        "per_class_metrics": {
            "Fresh": {"precision": per_class_p[0], "recall": per_class_r[0], "f1": per_class_f1[0], "support": int(per_class_supp[0])},
            "Semi-fresh": {"precision": per_class_p[1], "recall": per_class_r[1], "f1": per_class_f1[1], "support": int(per_class_supp[1])},
            "Rotten": {"precision": per_class_p[2], "recall": per_class_r[2], "f1": per_class_f1[2], "support": int(per_class_supp[2])},
        },
        "test_samples": len(y_true),
        "model_name": "MobileNetV3-Large",
        "class_mapping": CLASS_MAP,
        "environment": "GTX 1650, 4GB VRAM, AMP Enabled"
    }
    with open(os.path.join(REPORTS_DIR, "test_results.json"), "w") as f:
        json.dump(test_res, f, indent=2)
        
    with open(os.path.join(REPORTS_DIR, "sample_predictions.json"), "w") as f:
        json.dump(sample_preds, f, indent=2)
        
    # Classification Report Text
    cr = classification_report(y_true, y_pred, target_names=["Fresh", "Semi-fresh", "Rotten"])
    with open(os.path.join(REPORTS_DIR, "classification_report.txt"), "w") as f:
        f.write(cr)
        
    # Markdown Report
    with open(os.path.join(REPORTS_DIR, "training_report.md"), "w") as f:
        f.write("# POOTHAN Freshness Classification Baseline\n\n")
        f.write("## Dataset\n")
        f.write(f"- total: {len(df)}\n")
        f.write(f"- train: {len(train_df)}\n")
        f.write(f"- validation: {len(val_df)}\n")
        f.write(f"- test: {len(test_df)}\n")
        f.write(f"- classes: Fresh, Semi-fresh, Rotten\n\n")
        f.write("## Model\n")
        f.write("- MobileNetV3-Large\n")
        f.write("- pretrained weights: ImageNet1k_V1\n")
        f.write("- classifier configuration: Replaced final linear layer for 3 classes\n\n")
        f.write("## Hardware\n")
        f.write("- GPU: NVIDIA GeForce GTX 1650\n")
        f.write("- VRAM: 4 GB\n")
        f.write("- RAM: 8 GB\n")
        f.write("- CUDA: Available\n")
        f.write(f"- PyTorch: {torch.__version__}\n\n")
        f.write("## Training Configuration\n")
        f.write(f"- image size: {IMG_SIZE}\n")
        f.write(f"- batch size: {BATCH_SIZE}\n")
        f.write(f"- workers: {NUM_WORKERS}\n")
        f.write("- optimizer: AdamW\n")
        f.write(f"- learning rate: {LR}\n")
        f.write("- scheduler: ReduceLROnPlateau\n")
        f.write(f"- epochs: {EPOCHS}\n")
        f.write(f"- AMP: {True if scaler else False}\n")
        f.write(f"- seed: {SEED}\n")
        f.write("- augmentations: RandomResizedCrop, RandomHorizontalFlip, RandomRotation, ColorJitter\n\n")
        f.write("## Training Results\n")
        f.write(f"- best validation accuracy: {best_val_acc:.4f}\n")
        f.write(f"- best validation loss: {best_val_loss:.4f}\n")
        f.write(f"- epoch of best checkpoint: {best_epoch}\n")
        f.write(f"- final training accuracy: {history['train_acc'][-1]:.4f}\n")
        f.write(f"- final validation accuracy: {history['val_acc'][-1]:.4f}\n\n")
        f.write("## IMPORTANT SCIENTIFIC LIMITATION\n")
        f.write("Dataset 1 provides freshness categories but does not provide verified remaining-shelf-life ground truth.\n")
        f.write("Therefore this model predicts: **Freshness condition/class**.\n")
        f.write("It does NOT predict: Remaining shelf life in days.\n")

    # Output for LLM
    print(f"\n================ SUMMARY ================")
    print(f"Best Val Acc: {best_val_acc:.4f}")
    print(f"Best Val Loss: {best_val_loss:.4f}")
    print(f"Best Epoch: {best_epoch}")
    print(f"Test Acc: {acc:.4f}")
    print(f"Test Macro P: {mac_p:.4f} R: {mac_r:.4f} F1: {mac_f1:.4f}")
    print(f"Train Time: {training_time:.2f}s")

if __name__ == "__main__":
    main()
