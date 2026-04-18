from .base import Node
from image_processing.algorithms import gaussian_blur, sobel_edge_enhancement, gamma_correction


class GaussianBlurNode(Node):
    """高斯滤波节点"""
    
    NODE_TYPE = "gaussian_blur"
    NODE_NAME = "高斯滤波"
    
    def __init__(self, scene):
        # 初始化参数
        self._kernel_size = 5  # 高斯核大小
        self._sigma_x = 0  # X方向标准差
        
        # 调用父类初始化
        super().__init__(scene, title=self.NODE_NAME)
        
        # 调整节点高度
        self.height = 130
        self.update_socket_positions()
    
    def get_parameters(self):
        """获取节点参数"""
        return {
            "kernel_size": self._kernel_size,
            "sigma_x": self._sigma_x
        }
    
    def set_parameters(self, params):
        """设置节点参数"""
        if "kernel_size" in params:
            kernel_size = int(params["kernel_size"])
            # 确保是正奇数
            if kernel_size < 1:
                kernel_size = 1
            if kernel_size % 2 == 0:
                kernel_size += 1
            self._kernel_size = kernel_size
        
        if "sigma_x" in params:
            self._sigma_x = float(params["sigma_x"])
        
        # 发送参数改变信号
        self.signals.parameters_changed.emit(self)
    
    def process(self, input_data):
        """处理输入数据"""
        if input_data is None:
            return None
        
        return gaussian_blur(
            input_data,
            kernel_size=self._kernel_size,
            sigma_x=self._sigma_x
        )


class SobelEdgeEnhancementNode(Node):
    """Sobel边缘增强节点"""
    
    NODE_TYPE = "sobel_edge_enhancement"
    NODE_NAME = "边缘增强"
    
    def __init__(self, scene):
        # 初始化参数
        self._weight = 0.5  # 边缘叠加权重
        
        # 调用父类初始化
        super().__init__(scene, title=self.NODE_NAME)
        
        # 调整节点高度
        self.height = 120
        self.update_socket_positions()
    
    def get_parameters(self):
        """获取节点参数"""
        return {
            "weight": self._weight
        }
    
    def set_parameters(self, params):
        """设置节点参数"""
        if "weight" in params:
            weight = float(params["weight"])
            # 确保在0-1范围内
            weight = max(0, min(1, weight))
            self._weight = weight
        
        # 发送参数改变信号
        self.signals.parameters_changed.emit(self)
    
    def process(self, input_data):
        """处理输入数据"""
        if input_data is None:
            return None
        
        return sobel_edge_enhancement(
            input_data,
            weight=self._weight
        )


class GammaCorrectionNode(Node):
    """Gamma变换节点"""
    
    NODE_TYPE = "gamma_correction"
    NODE_NAME = "Gamma变换"
    
    def __init__(self, scene):
        # 初始化参数
        self._gamma = 1.0  # Gamma值
        
        # 调用父类初始化
        super().__init__(scene, title=self.NODE_NAME)
        
        # 调整节点高度
        self.height = 120
        self.update_socket_positions()
    
    def get_parameters(self):
        """获取节点参数"""
        return {
            "gamma": self._gamma
        }
    
    def set_parameters(self, params):
        """设置节点参数"""
        if "gamma" in params:
            gamma = float(params["gamma"])
            # 确保为正数
            if gamma < 0.1:
                gamma = 0.1
            self._gamma = gamma
        
        # 发送参数改变信号
        self.signals.parameters_changed.emit(self)
    
    def process(self, input_data):
        """处理输入数据"""
        if input_data is None:
            return None
        
        return gamma_correction(
            input_data,
            gamma=self._gamma
        )


# 节点注册表
NODE_REGISTRY = {
    GaussianBlurNode.NODE_TYPE: GaussianBlurNode,
    SobelEdgeEnhancementNode.NODE_TYPE: SobelEdgeEnhancementNode,
    GammaCorrectionNode.NODE_TYPE: GammaCorrectionNode,
}


def create_node(node_type, scene):
    """
    根据节点类型创建节点实例
    
    参数:
        node_type: 节点类型字符串
        scene: 图形场景
    
    返回:
        节点实例，如果类型不存在则返回None
    """
    if node_type in NODE_REGISTRY:
        return NODE_REGISTRY[node_type](scene)
    return None
