import cv2
import numpy as np


def gaussian_blur(image, kernel_size=5, sigma_x=0):
    """
    高斯滤波
    
    参数:
        image: 输入图像 (numpy.ndarray)
        kernel_size: 高斯核大小，必须为正奇数
        sigma_x: X方向的标准差
    
    返回:
        滤波后的图像
    """
    # 确保kernel_size是正奇数
    kernel_size = max(1, kernel_size)
    if kernel_size % 2 == 0:
        kernel_size += 1
    
    return cv2.GaussianBlur(image, (kernel_size, kernel_size), sigma_x)


def sobel_edge_enhancement(image, weight=0.5):
    """
    基于Sobel边缘叠加的图像边缘增强
    
    参数:
        image: 输入图像 (numpy.ndarray)
        weight: 边缘叠加的权重，范围0-1
    
    返回:
        边缘增强后的图像
    """
    # 确保权重在0-1范围内
    weight = max(0, min(1, weight))
    
    # 转换为灰度图进行边缘检测
    if len(image.shape) == 3:
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    else:
        gray = image.copy()
    
    # Sobel边缘检测
    sobel_x = cv2.Sobel(gray, cv2.CV_64F, 1, 0, ksize=3)
    sobel_y = cv2.Sobel(gray, cv2.CV_64F, 0, 1, ksize=3)
    
    # 计算边缘强度
    edge_magnitude = cv2.magnitude(sobel_x, sobel_y)
    
    # 归一化边缘强度到0-255
    edge_magnitude = cv2.normalize(edge_magnitude, None, 0, 255, cv2.NORM_MINMAX).astype(np.uint8)
    
    # 如果是彩色图像，需要转换为相同的通道数
    if len(image.shape) == 3:
        edge_magnitude = cv2.cvtColor(edge_magnitude, cv2.COLOR_GRAY2BGR)
    
    # 叠加边缘和原图
    enhanced = cv2.addWeighted(image, 1 - weight, edge_magnitude, weight, 0)
    
    return enhanced


def gamma_correction(image, gamma=1.0):
    """
    Gamma变换
    
    参数:
        image: 输入图像 (numpy.ndarray)
        gamma: Gamma值，正数
    
    返回:
        Gamma变换后的图像
    """
    # 确保gamma为正数
    gamma = max(0.1, gamma)
    
    # 构建查找表
    inv_gamma = 1.0 / gamma
    table = np.array([((i / 255.0) ** inv_gamma) * 255 for i in np.arange(0, 256)]).astype(np.uint8)
    
    # 应用查找表
    return cv2.LUT(image, table)


def process_chain(image, processing_steps):
    """
    按顺序执行链式处理
    
    参数:
        image: 输入图像
        processing_steps: 处理步骤列表，每个元素包含 (处理函数, 参数字典)
    
    返回:
        处理后的图像
    """
    result = image.copy()
    
    for step in processing_steps:
        if len(step) == 2:
            func, params = step
            result = func(result, **params)
        else:
            func = step
            result = func(result)
    
    return result
