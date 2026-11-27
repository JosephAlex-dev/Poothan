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
EPOCHS = 3
LR = 1e-3
WEIGHT_DECAY = 1e-4
IMG_SIZE = 224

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

class FoodDataset(Dataset):
    def __init__(self, df, root_dir, class_map, transform=None):
        self.df = df
        self.root_dir = root_dir
        self.class_map = class_map
        self.transform = transform

    def __len__(self):
        return len(self.df)

    def __getitem__(self, idx):
        row = self.df.iloc[idx]
        img_path = os.path.join(self.root_dir, row['image_path'])
        
        try:
            image = Image.open(img_path).convert("RGB")
        except:
            image = Image.new("RGB", (IMG_SIZE, IMG_SIZE))
            
        label = self.class_map[row['food_type']]
        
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
    
    ax1.plot(epochs, history['train_loss'], label='Train Loss')
    ax1.plot(epochs, history['val_loss'], label='Val Loss')
    ax1.set_title('Loss vs Epoch')
    ax1.set_xlabel('Epoch')
    ax1.set_ylabel('Loss')
    ax1.legend()
    
    ax2.plot(epochs, history['train_acc'], label='Train Acc')
    ax2.plot(epochs, history['val_acc'], label='Val Acc')
    ax2.set_title('Accuracy vs Epoch')
    ax2.set_xlabel('Epoch')
    ax2.set_ylabel('Accuracy')
    ax2.legend()
    
    plt.tight_layout()
    plt.savefig(out_path)
    plt.close()

def plot_confusion_matrix(y_true, y_pred, labels, out_path):
    cm = confusion_matrix(y_true, y_pred, labels=range(len(labels)))
    plt.figure(figsize=(10, 8))
    sns.heatmap(cm, annot=True, fmt='d', cmap='Blues', xticklabels=labels, yticklabels=labels)
    plt.xlabel('Predicted')
    plt.ylabel('Actual')
    plt.title('Confusion Matrix (Food Type)')
    plt.tight_layout()
    plt.savefig(out_path)
    plt.close()

def main():
    set_seed(SEED)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"Using device: {device}")
    
    df = pd.read_csv(META_PATH)
    
    unique_foods = sorted(df['food_type'].unique())
    CLASS_MAP = {food: idx for idx, food in enumerate(unique_foods)}
    INV_CLASS_MAP = {idx: food for food, idx in CLASS_MAP.items()}
    NUM_CLASSES = len(unique_foods)
    
    print(f"Discovered Food Classes ({NUM_CLASSES}): {unique_foods}")
    
    train_df = df[df['split'] == 'train']
    val_df = df[df['split'] == 'validation']
    test_df = df[df['split'] == 'test']
    
    train_transform, val_test_transform = get_transforms()
    
    train_ds = FoodDataset(train_df, DATA_DIR, CLASS_MAP, transform=train_transform)
    val_ds = FoodDataset(val_df, DATA_DIR, CLASS_MAP, transform=val_test_transform)
    test_ds = FoodDataset(test_df, DATA_DIR, CLASS_MAP, transform=val_test_transform)
    
    train_loader = DataLoader(train_ds, batch_size=BATCH_SIZE, shuffle=True, num_workers=NUM_WORKERS, pin_memory=True)
    val_loader = DataLoader(val_ds, batch_size=BATCH_SIZE, shuffle=False, num_workers=NUM_WORKERS, pin_memory=True)
    test_loader = DataLoader(test_ds, batch_size=BATCH_SIZE, shuffle=False, num_workers=NUM_WORKERS, pin_memory=True)
    
    model = models.mobilenet_v3_large(weights=MobileNet_V3_Large_Weights.IMAGENET1K_V1)
    
    in_features = model.classifier[3].in_features
    model.classifier[3] = nn.Linear(in_features, NUM_CLASSES)
    model = model.to(device)
    
    criterion = nn.CrossEntropyLoss()
    optimizer = optim.AdamW(model.parameters(), lr=LR, weight_decay=WEIGHT_DECAY)
    EPOCHS = 1
    scheduler = optim.lr_scheduler.ReduceLROnPlateau(optimizer, mode='max', factor=0.1, patience=3)
    scaler = torch.amp.GradScaler('cuda') if torch.cuda.is_available() else None
    
    history = {'train_loss': [], 'train_acc': [], 'val_loss': [], 'val_acc': [], 'lr': []}
    best_val_acc = 0.0
    best_val_loss = float('inf')
    best_epoch = 0
    
    start_time = time.time()
    
    for epoch in range(1, EPOCHS + 1):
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
            }, os.path.join(MODELS_DIR, "poothan_food_mobilenetv3_best.pth"))
            
    training_time = time.time() - start_time
    
    torch.save({
        'epoch': EPOCHS,
        'model_state_dict': model.state_dict(),
        'optimizer_state_dict': optimizer.state_dict(),
        'val_acc': epoch_val_acc,
        'class_mapping': CLASS_MAP,
        'model_architecture': 'mobilenet_v3_large',
        'img_size': IMG_SIZE,
        'seed': SEED
    }, os.path.join(MODELS_DIR, "poothan_food_mobilenetv3_final.pth"))

    pd.DataFrame(history).to_csv(os.path.join(REPORTS_DIR, "food_training_history.csv"), index_label='epoch')
    plot_curves(history, os.path.join(REPORTS_DIR, "food_training_curves.png"))
    
    print("Evaluating Best Model on Test Set...")
    checkpoint = torch.load(os.path.join(MODELS_DIR, "poothan_food_mobilenetv3_best.pth"), weights_only=True)
    model.load_state_dict(checkpoint['model_state_dict'])
    model.eval()
    
    y_true = []
    y_pred = []
    
    with torch.no_grad():
        for inputs, targets, _ in test_loader:
            inputs, targets = inputs.to(device), targets.to(device)
            if scaler:
                with torch.amp.autocast('cuda'):
                    outputs = model(inputs)
            else:
                outputs = model(inputs)
                
            _, predicted = outputs.max(1)
            y_true.extend(targets.cpu().numpy())
            y_pred.extend(predicted.cpu().numpy())
            
    acc = accuracy_score(y_true, y_pred)
    mac_p, mac_r, mac_f1, _ = precision_recall_fscore_support(y_true, y_pred, average='macro', zero_division=0)
    per_class_p, per_class_r, per_class_f1, per_class_supp = precision_recall_fscore_support(y_true, y_pred, labels=range(NUM_CLASSES), zero_division=0)
    
    plot_confusion_matrix(y_true, y_pred, unique_foods, os.path.join(REPORTS_DIR, "food_confusion_matrix.png"))
    
    per_class_dict = {}
    for i, food in enumerate(unique_foods):
        per_class_dict[food] = {
            "precision": float(per_class_p[i]),
            "recall": float(per_class_r[i]),
            "f1": float(per_class_f1[i]),
            "support": int(per_class_supp[i])
        }
        
    test_res = {
        "accuracy": float(acc),
        "macro_precision": float(mac_p),
        "macro_recall": float(mac_r),
        "macro_f1": float(mac_f1),
        "per_class_metrics": per_class_dict,
        "test_samples": len(y_true),
        "model_name": "MobileNetV3-Large",
        "class_mapping": CLASS_MAP,
    }
    with open(os.path.join(REPORTS_DIR, "food_test_results.json"), "w") as f:
        json.dump(test_res, f, indent=2)
        
    cr = classification_report(y_true, y_pred, target_names=unique_foods)
    with open(os.path.join(REPORTS_DIR, "food_classification_report.txt"), "w") as f:
        f.write(cr)
        
    with open(os.path.join(REPORTS_DIR, "food_training_report.md"), "w") as f:
        f.write("# POOTHAN Food Identification Baseline\n\n")
        f.write("## Dataset\n")
        f.write(f"- total: {len(df)}\n")
        f.write(f"- train: {len(train_df)}\n")
        f.write(f"- validation: {len(val_df)}\n")
        f.write(f"- test: {len(test_df)}\n")
        f.write(f"- classes ({NUM_CLASSES}): {', '.join(unique_foods)}\n\n")
        f.write("## Model\n")
        f.write("- MobileNetV3-Large\n")
        f.write("- pretrained weights: ImageNet1k_V1\n")
        f.write(f"- classifier configuration: Replaced final linear layer for {NUM_CLASSES} classes\n\n")
        f.write("## Training Configuration\n")
        f.write(f"- image size: {IMG_SIZE}\n")
        f.write(f"- batch size: {BATCH_SIZE}\n")
        f.write(f"- workers: {NUM_WORKERS}\n")
        f.write("- optimizer: AdamW\n")
        f.write(f"- learning rate: {LR}\n")
        f.write("- scheduler: ReduceLROnPlateau\n")
        f.write(f"- epochs: {EPOCHS}\n")
        f.write(f"- AMP: {True if scaler else False}\n")
        f.write(f"- seed: {SEED}\n\n")
        f.write("## Training Results\n")
        f.write(f"- best validation accuracy: {best_val_acc:.4f}\n")
        f.write(f"- best validation loss: {best_val_loss:.4f}\n")
        f.write(f"- epoch of best checkpoint: {best_epoch}\n")
        f.write(f"- final training accuracy: {history['train_acc'][-1]:.4f}\n")
        f.write(f"- final validation accuracy: {history['val_acc'][-1]:.4f}\n\n")
        f.write("## Test Metrics\n")
        f.write(f"- Test Accuracy: {acc:.4f}\n")
        f.write(f"- Macro Precision: {mac_p:.4f}\n")
        f.write(f"- Macro Recall: {mac_r:.4f}\n")
        f.write(f"- Macro F1: {mac_f1:.4f}\n")

    print(f"\n================ SUMMARY ================")
    print(f"Best Val Acc: {best_val_acc:.4f}")
    print(f"Test Acc: {acc:.4f}")
    print(f"Test Macro P: {mac_p:.4f} R: {mac_r:.4f} F1: {mac_f1:.4f}")
    print(f"Train Time: {training_time:.2f}s")

if __name__ == "__main__":
    main()
