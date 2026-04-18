#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试模块导入
"""

import sys
import io

# 设置标准输出编码为UTF-8
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

print("=" * 50)
print("测试模块导入...")
print("=" * 50)

try:
    # 测试图像处理算法模块
    print("\n1. 测试 image_processing.algorithms 模块...")
    from image_processing.algorithms import gaussian_blur, sobel_edge_enhancement, gamma_correction, process_chain
    print("   [OK] 成功导入: gaussian_blur, sobel_edge_enhancement, gamma_correction, process_chain")
except ImportError as e:
    print(f"   [FAIL] 导入失败: {e}")
    sys.exit(1)

try:
    # 测试节点基类模块
    print("\n2. 测试 nodes.base 模块...")
    from nodes.base import (
        Node, Socket, Connection,
        SocketType, SocketPosition,
        GraphicsNode, GraphicsSocket, GraphicsConnection,
        NodeSignal, SocketSignal
    )
    print("   [OK] 成功导入: Node, Socket, Connection 等基类")
except ImportError as e:
    print(f"   [FAIL] 导入失败: {e}")
    sys.exit(1)

try:
    # 测试具体算法节点模块
    print("\n3. 测试 nodes.algorithm_nodes 模块...")
    from nodes.algorithm_nodes import (
        GaussianBlurNode,
        SobelEdgeEnhancementNode,
        GammaCorrectionNode,
        NODE_REGISTRY,
        create_node
    )
    print("   [OK] 成功导入: GaussianBlurNode, SobelEdgeEnhancementNode, GammaCorrectionNode")
    print(f"   [OK] 节点注册表: {list(NODE_REGISTRY.keys())}")
except ImportError as e:
    print(f"   [FAIL] 导入失败: {e}")
    sys.exit(1)

try:
    # 测试OpenCV和numpy
    print("\n4. 测试第三方库...")
    import cv2
    import numpy as np
    print(f"   [OK] OpenCV版本: {cv2.__version__}")
    print(f"   [OK] NumPy版本: {np.__version__}")
except ImportError as e:
    print(f"   [FAIL] 导入失败: {e}")
    sys.exit(1)

try:
    # 测试PyQt5
    print("\n5. 测试 PyQt5...")
    from PyQt5.QtWidgets import QApplication
    from PyQt5.QtCore import Qt
    print("   [OK] 成功导入 PyQt5.QtWidgets 和 PyQt5.QtCore")
except ImportError as e:
    print(f"   [FAIL] 导入失败: {e}")
    sys.exit(1)

print("\n" + "=" * 50)
print("所有模块导入成功！")
print("=" * 50)

# 测试图像处理算法
print("\n" + "=" * 50)
print("测试图像处理算法...")
print("=" * 50)

try:
    # 创建测试图像
    test_image = np.random.randint(0, 255, (100, 100, 3), dtype=np.uint8)
    print(f"\n测试图像大小: {test_image.shape}")
    
    # 测试高斯滤波
    print("\n测试高斯滤波...")
    blurred = gaussian_blur(test_image, kernel_size=5)
    print(f"   [OK] 输出图像大小: {blurred.shape}")
    
    # 测试Sobel边缘增强
    print("\n测试Sobel边缘增强...")
    enhanced = sobel_edge_enhancement(test_image, weight=0.5)
    print(f"   [OK] 输出图像大小: {enhanced.shape}")
    
    # 测试Gamma变换
    print("\n测试Gamma变换...")
    gamma_corrected = gamma_correction(test_image, gamma=1.5)
    print(f"   [OK] 输出图像大小: {gamma_corrected.shape}")
    
    # 测试链式处理
    print("\n测试链式处理...")
    processing_steps = [
        (gaussian_blur, {"kernel_size": 5}),
        (sobel_edge_enhancement, {"weight": 0.5}),
        (gamma_correction, {"gamma": 1.5})
    ]
    result = process_chain(test_image, processing_steps)
    print(f"   [OK] 输出图像大小: {result.shape}")
    
except Exception as e:
    print(f"   [FAIL] 测试失败: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

print("\n" + "=" * 50)
print("所有测试通过！")
print("=" * 50)
print("\n项目已准备就绪，可以运行 main.py 启动应用程序。")
