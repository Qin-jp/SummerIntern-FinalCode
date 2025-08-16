# Copyright 2020 Tsinghua SPMI Lab / Tasi, Author: Jingpeng Qin (qinjp91@gmail.com)
# This script is used to split a dataset into training, validation, and test sets

import os
import shutil
import random

random.seed(42)

def split_folders(source_dir, target_dir, train_ratio=0.8, val_ratio=0.1, test_ratio=0.1):
    """
    将源文件夹中的子文件夹按照给定比例划分为训练集、验证集和测试集
    
    参数:
        source_dir: 源文件夹路径，包含要划分的子文件夹
        target_dir: 目标根目录，划分后的数据集将保存在此目录下
        train_ratio: 训练集比例
        val_ratio: 验证集比例
        test_ratio: 测试集比例
    """
    # 验证比例总和是否为1
    assert abs((train_ratio + val_ratio + test_ratio) - 1.0) < 0.001, "比例总和必须为1"
    
    # 创建目标目录结构
    train_dir = os.path.join(target_dir, 'train')
    val_dir = os.path.join(target_dir, 'val')
    test_dir = os.path.join(target_dir, 'test')
    
    os.makedirs(train_dir, exist_ok=True)
    os.makedirs(val_dir, exist_ok=True)
    os.makedirs(test_dir, exist_ok=True)
    
    # 获取所有子文件夹
    subfolders = [f for f in os.listdir(source_dir) 
                 if os.path.isdir(os.path.join(source_dir, f))]
    
    # 随机打乱子文件夹顺序
    random.shuffle(subfolders)
    
    total = len(subfolders)
    train_end = int(total * train_ratio)
    val_end = train_end + int(total * val_ratio)
    # 划分数据集
    train_folders = subfolders[:train_end]
    val_folders = subfolders[train_end:val_end]
    test_folders = subfolders[val_end:]
    
    print(f"总文件夹数: {total}")
    print(f"训练集: {len(train_folders)} 个文件夹")
    print(f"验证集: {len(val_folders)} 个文件夹")
    print(f"测试集: {len(test_folders)} 个文件夹")
    
    # 复制文件到相应目录
    def copy_files(folders, dest_dir):
        for folder in folders:
            src_path = os.path.join(source_dir, folder)
            dst_path = os.path.join(dest_dir, folder)
            shutil.copytree(src_path, dst_path)
    
    print("正在复制训练集...")
    copy_files(train_folders, train_dir)
    
    print("正在复制验证集...")
    copy_files(val_folders, val_dir)
    
    print("正在复制测试集...")
    copy_files(test_folders, test_dir)
    
    print("数据集划分完成!")

# 使用示例
if __name__ == "__main__":
    source_directory = "/home/JingpengQin/travel_guide/final_data/处理结果"  # 替换为你的源文件夹路径
    target_directory = "/home/JingpengQin/travel_guide/TravelGuideDataset"  # 替换为你的目标文件夹路径
    
    split_folders(source_directory, target_directory)