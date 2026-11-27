import os
import torch
import torch.nn as nn
import torch.optim as optim
from torchvision import datasets, transforms, models
from torchvision.models import efficientnet_b0, EfficientNet_B0_Weights
from torch.utils.data import DataLoader
import argparse

def train_custom_food_model(dataset_dir, epochs=5, batch_size=64):
    """
    Fine-tunes the EfficientNet-B0 food detector on your custom dataset.
    
    Directory structure should be:
    dataset_dir/
        train/
            Grapes/
                img1.jpg
                img2.jpg
            Cocoa Beans/
                img1.jpg
            Lemon/
                ...
        val/
            Grapes/
            Cocoa Beans/
    """
    print(f"Loading dataset from {dataset_dir}...")
    
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"Using device: {device}")

    # Standard ImageNet transforms
    data_transforms = {
        'train': transforms.Compose([
            transforms.RandomResizedCrop(224),
            transforms.RandomHorizontalFlip(),
            transforms.ToTensor(),
            transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225])
        ]),
        'val': transforms.Compose([
            transforms.Resize(256),
            transforms.CenterCrop(224),
            transforms.ToTensor(),
            transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225])
        ]),
    }

    try:
        image_datasets = {
            x: datasets.ImageFolder(os.path.join(dataset_dir, x), data_transforms[x])
            for x in ['train', 'val']
        }
    except FileNotFoundError:
        print(f"Error: Could not find 'train' and 'val' folders in {dataset_dir}")
        print("Please structure your data as dataset/train/<class_name>/ and dataset/val/<class_name>/")
        return

    dataloaders = {
        x: DataLoader(image_datasets[x], batch_size=batch_size, shuffle=True, num_workers=4, pin_memory=True, prefetch_factor=2)
        for x in ['train', 'val']
    }
    dataset_sizes = {x: len(image_datasets[x]) for x in ['train', 'val']}
    class_names = image_datasets['train'].classes

    print(f"Found {len(class_names)} custom classes: {class_names}")

    # Load pre-trained model
    print("Loading base EfficientNet-B0 model...")
    model = efficientnet_b0(weights=EfficientNet_B0_Weights.DEFAULT)

    # Freeze all layers except the last classifier layer to train faster
    for param in model.parameters():
        param.requires_grad = False

    # Replace the final layer to match the number of your custom classes
    num_ftrs = model.classifier[1].in_features
    model.classifier[1] = nn.Linear(num_ftrs, len(class_names))
    
    # Base directory for saving weights (backend/app)
    base_dir = os.path.dirname(os.path.abspath(__file__))
    app_dir = os.path.dirname(os.path.dirname(base_dir))
    weights_path = os.path.join(app_dir, 'custom_food_detector.pth')
    classes_path = os.path.join(app_dir, 'custom_food_classes.txt')

    # RESUME CHECKPOINT LOGIC: If a previous partial save exists, load it so we don't start from scratch!
    if os.path.exists(weights_path):
        print(f"Found existing '{weights_path}'! Resuming training from previous weights...")
        try:
            model.load_state_dict(torch.load(weights_path, map_location=device, weights_only=True))
        except Exception as e:
            print("Could not load previous weights (architecture mismatch?), starting fresh.")
            
    model = model.to(device)

    criterion = nn.CrossEntropyLoss()
    # Optimize ONLY the classifier layer
    optimizer = optim.Adam(model.classifier[1].parameters(), lr=0.001)

    print("Starting training...")
    best_acc = 0.0

    # Ensure class names are always saved right at the start
    with open(classes_path, 'w') as f:
        for cls in class_names:
            f.write(f"{cls}\n")

    for epoch in range(epochs):
        print(f'\nEpoch {epoch+1}/{epochs}')
        print('-' * 10)

        for phase in ['train', 'val']:
            if phase == 'train':
                model.train()
            else:
                model.eval()

            running_loss = 0.0
            running_corrects = 0
            batch_count = 0

            for inputs, labels in dataloaders[phase]:
                inputs = inputs.to(device)
                labels = labels.to(device)

                optimizer.zero_grad()

                with torch.set_grad_enabled(phase == 'train'):
                    outputs = model(inputs)
                    _, preds = torch.max(outputs, 1)
                    loss = criterion(outputs, labels)

                    if phase == 'train':
                        loss.backward()
                        optimizer.step()

                running_loss += loss.item() * inputs.size(0)
                running_corrects += torch.sum(preds == labels.data)
                
                batch_count += 1
                
                # INTERMEDIATE SAVING: Save every 100 batches so we don't lose progress if user pauses
                if phase == 'train' and batch_count % 100 == 0:
                    print(f"[{batch_count * batch_size} / {dataset_sizes['train']} images] Saving partial progress...")
                    torch.save(model.state_dict(), weights_path)

            epoch_loss = running_loss / dataset_sizes[phase]
            epoch_acc = running_corrects.double() / dataset_sizes[phase]

            print(f'{phase.capitalize()} Loss: {epoch_loss:.4f} Acc: {epoch_acc:.4f}')

            # Save the best model officially
            if phase == 'val' and epoch_acc > best_acc:
                best_acc = epoch_acc
                torch.save(model.state_dict(), weights_path)

    print(f'Training complete. Best Validation Accuracy: {best_acc:4f}')
    print(f"Model saved to {weights_path}")
    print(f"Class mapping saved to {classes_path}")

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Fine-tune food detector on custom dataset')
    parser.add_argument('--dataset', type=str, required=True, help='Path to dataset directory containing train/ and val/ folders')
    parser.add_argument('--epochs', type=int, default=5, help='Number of training epochs')
    args = parser.parse_args()
    
    train_custom_food_model(args.dataset, args.epochs)
