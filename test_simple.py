#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
简单测试脚本
"""

import sys

print("Testing imports...")

try:
    from image_processing.algorithms import gaussian_blur, sobel_edge_enhancement, gamma_correction
    print("OK: image_processing.algorithms")
except Exception as e:
    print(f"FAIL: image_processing.algorithms - {e}")
    sys.exit(1)

try:
    from nodes.base import Node, Socket, Connection
    print("OK: nodes.base")
except Exception as e:
    print(f"FAIL: nodes.base - {e}")
    sys.exit(1)

try:
    from nodes.algorithm_nodes import GaussianBlurNode, SobelEdgeEnhancementNode, GammaCorrectionNode
    print("OK: nodes.algorithm_nodes")
except Exception as e:
    print(f"FAIL: nodes.algorithm_nodes - {e}")
    sys.exit(1)

try:
    import cv2
    import numpy as np
    print(f"OK: OpenCV {cv2.__version__}, NumPy {np.__version__}")
except Exception as e:
    print(f"FAIL: OpenCV/NumPy - {e}")
    sys.exit(1)

try:
    from PyQt5.QtWidgets import QApplication
    print("OK: PyQt5")
except Exception as e:
    print(f"FAIL: PyQt5 - {e}")
    sys.exit(1)

# Test algorithms
print("\nTesting algorithms...")

try:
    test_image = np.random.randint(0, 255, (100, 100, 3), dtype=np.uint8)
    
    result = gaussian_blur(test_image, kernel_size=5)
    print(f"OK: gaussian_blur - input {test_image.shape}, output {result.shape}")
    
    result = sobel_edge_enhancement(test_image, weight=0.5)
    print(f"OK: sobel_edge_enhancement - input {test_image.shape}, output {result.shape}")
    
    result = gamma_correction(test_image, gamma=1.5)
    print(f"OK: gamma_correction - input {test_image.shape}, output {result.shape}")
    
except Exception as e:
    print(f"FAIL: algorithms - {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

print("\nAll tests passed!")
print("You can now run 'python main.py' to start the application.")
