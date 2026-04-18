import sys
import cv2
import numpy as np
from PyQt5.QtWidgets import (
    QMainWindow, QApplication, QWidget, QHBoxLayout, QVBoxLayout,
    QSplitter, QGraphicsView, QGraphicsScene, QMenuBar, QMenu,
    QAction, QFileDialog, QMessageBox, QLabel, QStatusBar,
    QToolBar, QPushButton, QGroupBox, QFormLayout, QSpinBox,
    QDoubleSpinBox, QSlider, QScrollArea, QFrame, QSizePolicy
)
from PyQt5.QtCore import Qt, QPointF, QRectF, pyqtSignal, QSize
from PyQt5.QtGui import QImage, QPixmap, QPainter, QColor, QPen, QFont, QIcon

from nodes import (
    GaussianBlurNode, SobelEdgeEnhancementNode, GammaCorrectionNode,
    Connection, NODE_REGISTRY, create_node
)


class ImageLabel(QLabel):
    """图像显示标签，支持缩放显示"""
    
    def __init__(self, title=""):
        super().__init__()
        self.title = title
        self._pixmap = None
        self._original_image = None  # 保存原始OpenCV图像
        self.setMinimumSize(400, 300)
        self.setAlignment(Qt.AlignCenter)
        self.setStyleSheet("""
            QLabel {
                background-color: #1a1a1a;
                border: 2px solid #333;
                border-radius: 5px;
            }
        """)
        self.setText(f"[{title}]\n请加载图像")
        self.setFont(QFont("Microsoft YaHei", 12))
        
        # 设置大小策略，确保可以正确缩放
        self.setSizePolicy(
            QSizePolicy.Expanding,
            QSizePolicy.Expanding
        )
        self.setMinimumSize(300, 200)
    
    def set_image(self, image):
        """设置图像（OpenCV格式，BGR）"""
        if image is None:
            self._pixmap = None
            self._original_image = None
            self.setText(f"[{self.title}]\n无图像")
            self.setPixmap(QPixmap())
            return
        
        # 保存原始图像的副本
        self._original_image = image.copy()
        
        # 转换为RGB格式
        if len(image.shape) == 3:
            image_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
            h, w, ch = image_rgb.shape
            bytes_per_line = ch * w
            # 创建QImage并进行深拷贝，确保数据安全
            q_image = QImage(image_rgb.data, w, h, bytes_per_line, QImage.Format_RGB888).copy()
        else:
            # 灰度图
            h, w = image.shape
            bytes_per_line = w
            # 创建QImage并进行深拷贝
            q_image = QImage(image.data, w, h, bytes_per_line, QImage.Format_Grayscale8).copy()
        
        self._pixmap = QPixmap.fromImage(q_image)
        self._update_display()
    
    def _update_display(self):
        """更新显示"""
        if self._pixmap is None or self._pixmap.isNull():
            return
        
        # 获取可用的显示区域大小（减去边距）
        # 使用contentsRect获取实际可用区域
        available_size = self.contentsRect().size()
        
        # 确保可用大小是有效的
        if available_size.width() <= 0 or available_size.height() <= 0:
            # 如果可用大小无效，使用widget的大小减去一些边距
            available_size = self.size() - QSize(20, 20)  # 减去边距
        
        # 缩放到适合可用区域的大小，保持宽高比
        scaled_pixmap = self._pixmap.scaled(
            available_size,
            Qt.KeepAspectRatio,
            Qt.SmoothTransformation
        )
        
        # 设置缩放后的图像
        self.setPixmap(scaled_pixmap)
        self.setText("")
    
    def resizeEvent(self, event):
        """大小改变事件"""
        super().resizeEvent(event)
        # 窗口大小改变时重新缩放图像
        self._update_display()


class NodeGraphicsScene(QGraphicsScene):
    """节点图形场景，处理节点和连接的创建"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        
        # 设置场景大小
        self.setSceneRect(-1000, -1000, 5000, 5000)
        
        # 网格设置
        self._grid_size = 20
        self._grid_squares = 5
        
        # 颜色设置
        self._color_background = QColor("#393939")
        self._color_light = QColor("#2f2f2f")
        self._color_dark = QColor("#292929")
        
        # 画笔设置
        self._pen_light = QPen(self._color_light)
        self._pen_light.setWidth(1)
        self._pen_dark = QPen(self._color_dark)
        self._pen_dark.setWidth(2)
        
        # 设置背景画刷
        self.setBackgroundBrush(self._color_background)
        
        # 节点列表
        self.nodes = []
        self.connections = []
        
        # 连接创建状态
        self._connection_start_socket = None
        self._temp_connection = None
    
    def drawBackground(self, painter, rect):
        """绘制背景网格"""
        super().drawBackground(painter, rect)
        
        # 创建网格
        left = int(rect.left())
        right = int(rect.right())
        top = int(rect.top())
        bottom = int(rect.bottom())
        
        # 对齐到网格
        first_left = left - (left % self._grid_size)
        first_top = top - (top % self._grid_size)
        
        # 计算线条数量
        lines_light = []
        lines_dark = []
        
        # 垂直线条
        for x in range(first_left, right, self._grid_size):
            if x % (self._grid_size * self._grid_squares) == 0:
                lines_dark.append(x)
            else:
                lines_light.append(x)
        
        # 水平线条
        for y in range(first_top, bottom, self._grid_size):
            if y % (self._grid_size * self._grid_squares) == 0:
                lines_dark.append(y)
            else:
                lines_light.append(y)
        
        # 绘制细网格线
        painter.setPen(self._pen_light)
        for x in lines_light:
            painter.drawLine(x, top, x, bottom)
        for y in lines_light:
            painter.drawLine(left, y, right, y)
        
        # 绘制粗网格线
        painter.setPen(self._pen_dark)
        for x in lines_dark:
            painter.drawLine(x, top, x, bottom)
        for y in lines_dark:
            painter.drawLine(left, y, right, y)


class NodeGraphicsView(QGraphicsView):
    """节点图形视图，支持拖拽、缩放等交互"""
    
    # 信号
    item_selected = pyqtSignal(object)  # 选中节点
    connection_created = pyqtSignal(object)  # 创建连接
    
    def __init__(self, scene, parent=None):
        super().__init__(scene, parent)
        
        self._scene = scene
        
        # 设置视图属性
        self.setRenderHints(QPainter.Antialiasing | 
                            QPainter.HighQualityAntialiasing |
                            QPainter.TextAntialiasing |
                            QPainter.SmoothPixmapTransform)
        
        self.setViewportUpdateMode(QGraphicsView.FullViewportUpdate)
        
        # 隐藏滚动条，使用拖拽移动
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        
        # 设置拖拽模式
        self.setTransformationAnchor(QGraphicsView.AnchorUnderMouse)
        self.setDragMode(QGraphicsView.RubberBandDrag)
        
        # 缩放相关
        self._zoom = 0
        self._zoom_step = 0.1
        self._zoom_range = [-5, 10]
        
        # 鼠标拖拽场景相关
        self._is_panning = False
        self._last_pan_point = QPointF()
        
        # 连接创建相关
        self._is_connecting = False
        self._start_socket = None
        self._temp_connection = None
    
    def wheelEvent(self, event):
        """滚轮事件，用于缩放"""
        # 计算缩放因子
        zoom_factor = 1 + self._zoom_step
        if event.angleDelta().y() < 0:
            zoom_factor = 1 / zoom_factor
            self._zoom -= 1
        else:
            self._zoom += 1
        
        # 限制缩放范围
        if self._zoom < self._zoom_range[0] or self._zoom > self._zoom_range[1]:
            if self._zoom < self._zoom_range[0]:
                self._zoom = self._zoom_range[0]
            else:
                self._zoom = self._zoom_range[1]
            return
        
        # 执行缩放
        self.scale(zoom_factor, zoom_factor)
    
    def mousePressEvent(self, event):
        """鼠标按下事件"""
        if event.button() == Qt.MiddleButton:
            # 中键按下，开始拖拽场景
            self._is_panning = True
            self._last_pan_point = event.pos()
            self.setCursor(Qt.ClosedHandCursor)
            event.accept()
            return
        
        elif event.button() == Qt.LeftButton:
            # 左键按下
            # 获取点击的图形项
            item = self.itemAt(event.pos())
            
            if item and hasattr(item, 'socket'):
                # 点击了Socket，开始创建连接
                socket = item.socket
                
                # 根据Socket类型决定连接方向
                # 输入Socket不能作为起点，输出Socket不能作为终点
                from nodes import SocketType
                
                if socket.socket_type == SocketType.OUTPUT:
                    # 输出Socket作为起点
                    self._is_connecting = True
                    self._start_socket = socket
                    
                    # 创建临时连接
                    self._temp_connection = Connection(start_socket=socket)
                    self._scene.addItem(self._temp_connection.graphics_connection)
                    
                    event.accept()
                    return
                
                elif socket.socket_type == SocketType.INPUT and self._is_connecting:
                    # 输入Socket作为终点，完成连接
                    if self._start_socket and self._start_socket != socket:
                        # 检查是否允许连接
                        if self._can_connect(self._start_socket, socket):
                            # 移除临时连接
                            if self._temp_connection:
                                self._temp_connection.remove()
                            
                            # 创建新连接
                            connection = Connection(
                                start_socket=self._start_socket,
                                end_socket=socket
                            )
                            self._scene.addItem(connection.graphics_connection)
                            self._scene.connections.append(connection)
                            
                            # 发送连接创建信号
                            self.connection_created.emit(connection)
                    
                    # 重置连接状态
                    self._reset_connection_state()
                    event.accept()
                    return
        
        # 调用父类处理
        super().mousePressEvent(event)
        
        # 发送选中信号
        if event.button() == Qt.LeftButton:
            selected_items = self._scene.selectedItems()
            for item in selected_items:
                if hasattr(item, 'node'):
                    self.item_selected.emit(item.node)
    
    def mouseMoveEvent(self, event):
        """鼠标移动事件"""
        if self._is_panning:
            # 拖拽场景
            delta = event.pos() - self._last_pan_point
            self._last_pan_point = event.pos()
            
            # 移动滚动条
            self.horizontalScrollBar().setValue(
                self.horizontalScrollBar().value() - delta.x()
            )
            self.verticalScrollBar().setValue(
                self.verticalScrollBar().value() - delta.y()
            )
            event.accept()
            return
        
        elif self._is_connecting and self._temp_connection:
            # 更新临时连接的终点
            scene_pos = self.mapToScene(event.pos())
            self._temp_connection.graphics_connection.set_end(scene_pos.x(), scene_pos.y())
            self._temp_connection.graphics_connection.update_path()
            event.accept()
            return
        
        super().mouseMoveEvent(event)
    
    def mouseReleaseEvent(self, event):
        """鼠标释放事件"""
        if event.button() == Qt.MiddleButton:
            # 中键释放，停止拖拽场景
            self._is_panning = False
            self.setCursor(Qt.ArrowCursor)
            event.accept()
            return
        
        elif event.button() == Qt.LeftButton:
            # 左键释放
            if self._is_connecting:
                # 获取释放位置的图形项
                item = self.itemAt(event.pos())
                
                if item and hasattr(item, 'socket'):
                    socket = item.socket
                    from nodes import SocketType
                    
                    if socket.socket_type == SocketType.INPUT:
                        # 输入Socket作为终点，完成连接
                        if self._start_socket and self._start_socket != socket:
                            if self._can_connect(self._start_socket, socket):
                                # 移除临时连接
                                if self._temp_connection:
                                    self._temp_connection.remove()
                                
                                # 创建新连接
                                connection = Connection(
                                    start_socket=self._start_socket,
                                    end_socket=socket
                                )
                                self._scene.addItem(connection.graphics_connection)
                                self._scene.connections.append(connection)
                                
                                # 发送连接创建信号
                                self.connection_created.emit(connection)
                
                # 重置连接状态
                self._reset_connection_state()
                event.accept()
                return
        
        super().mouseReleaseEvent(event)
    
    def _can_connect(self, start_socket, end_socket):
        """检查两个Socket是否可以连接"""
        from nodes import SocketType
        
        # 不能连接到同一个节点
        if start_socket.node == end_socket.node:
            return False
        
        # 输出只能连接到输入
        if start_socket.socket_type != SocketType.OUTPUT:
            return False
        if end_socket.socket_type != SocketType.INPUT:
            return False
        
        # 检查是否已经连接
        for connection in start_socket.connections:
            if connection.end_socket == end_socket:
                return False
        
        return True
    
    def _reset_connection_state(self):
        """重置连接创建状态"""
        self._is_connecting = False
        self._start_socket = None
        
        # 移除临时连接
        if self._temp_connection:
            self._temp_connection.remove()
            self._temp_connection = None


class ParameterPanel(QWidget):
    """参数设置面板"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self._current_node = None
        self._updating_controls = False  # 防止循环更新的标志
        self._init_ui()
    
    def _init_ui(self):
        """初始化UI"""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        
        # 标题
        title_label = QLabel("参数设置")
        title_label.setFont(QFont("Microsoft YaHei", 12, QFont.Bold))
        title_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(title_label)
        
        # 分隔线
        line = QFrame()
        line.setFrameShape(QFrame.HLine)
        line.setFrameShadow(QFrame.Sunken)
        layout.addWidget(line)
        
        # 滚动区域
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        
        # 参数内容
        self._content_widget = QWidget()
        self._content_layout = QVBoxLayout(self._content_widget)
        self._content_layout.setAlignment(Qt.AlignTop)
        
        scroll.setWidget(self._content_widget)
        layout.addWidget(scroll)
        
        # 提示标签
        self._hint_label = QLabel("请选择一个节点\n以设置参数")
        self._hint_label.setFont(QFont("Microsoft YaHei", 10))
        self._hint_label.setAlignment(Qt.AlignCenter)
        self._hint_label.setStyleSheet("color: #888;")
        self._content_layout.addWidget(self._hint_label)
        
        # 设置面板样式
        self.setStyleSheet("""
            ParameterPanel {
                background-color: #2a2a2a;
                border-radius: 5px;
            }
            QLabel {
                color: #eee;
            }
            QGroupBox {
                color: #eee;
                border: 1px solid #555;
                border-radius: 5px;
                margin-top: 10px;
                padding-top: 10px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px;
            }
            QSpinBox, QDoubleSpinBox {
                background-color: #3a3a3a;
                color: #eee;
                border: 1px solid #555;
                border-radius: 3px;
                padding: 3px;
            }
            QSlider::groove:horizontal {
                border: 1px solid #555;
                height: 8px;
                background: #3a3a3a;
                border-radius: 4px;
            }
            QSlider::handle:horizontal {
                background: #5a5a5a;
                border: 1px solid #777;
                width: 18px;
                margin: -5px 0;
                border-radius: 9px;
            }
            QSlider::handle:horizontal:hover {
                background: #7a7a7a;
            }
        """)
    
    def set_node(self, node):
        """设置当前节点"""
        try:
            self._current_node = node
            self._update_parameter_panel()
        except Exception as e:
            print(f"Error in set_node: {e}")
            import traceback
            traceback.print_exc()
    
    def _clear_content_layout(self):
        """安全清除内容布局"""
        try:
            # 从后往前清除，避免索引问题
            while self._content_layout.count() > 0:
                # 从最后一个位置移除
                item = self._content_layout.takeAt(self._content_layout.count() - 1)
                if item:
                    widget = item.widget()
                    if widget:
                        # 先断开所有信号连接
                        try:
                            widget.blockSignals(True)
                        except:
                            pass
                        # 从父项移除
                        widget.setParent(None)
                        # 延迟删除
                        widget.deleteLater()
        except Exception as e:
            print(f"Error in _clear_content_layout: {e}")
            import traceback
            traceback.print_exc()
    
    def _update_parameter_panel(self):
        """更新参数面板"""
        try:
            # 安全清除现有内容
            self._clear_content_layout()
            
            if self._current_node is None:
                # 显示提示
                hint_label = QLabel("请选择一个节点\n以设置参数")
                hint_label.setFont(QFont("Microsoft YaHei", 10))
                hint_label.setAlignment(Qt.AlignCenter)
                hint_label.setStyleSheet("color: #888;")
                self._content_layout.addWidget(hint_label)
                return
            
            # 显示节点名称
            node_name = QLabel(f"节点: {self._current_node.title}")
            node_name.setFont(QFont("Microsoft YaHei", 11, QFont.Bold))
            self._content_layout.addWidget(node_name)
            
            # 获取参数
            params = self._current_node.get_parameters()
            
            # 创建参数控件
            for param_name, param_value in params.items():
                self._create_param_control(param_name, param_value)
            
            # 添加伸缩项
            self._content_layout.addStretch()
            
        except Exception as e:
            print(f"Error in _update_parameter_panel: {e}")
            import traceback
            traceback.print_exc()
    
    def _create_param_control(self, param_name, param_value):
        """创建参数控件"""
        try:
            display_name = self._get_param_display_name(param_name)
            group = QGroupBox(display_name)
            form_layout = QFormLayout(group)
            
            if isinstance(param_value, int):
                # 整数参数
                spinbox = QSpinBox()
                spinbox.setRange(1, 99)
                spinbox.setValue(param_value)
                
                # 使用functools.partial代替lambda，避免闭包问题
                from functools import partial
                callback = partial(self._on_int_param_changed, param_name)
                spinbox.valueChanged.connect(callback)
                
                form_layout.addRow("值:", spinbox)
                
            elif isinstance(param_value, float):
                # 浮点数参数
                if param_name == "weight":
                    # 权重参数，范围0-1，使用滑块和数值框
                    self._create_weight_control(form_layout, param_name, param_value)
                else:
                    # 其他浮点数参数
                    self._create_float_control(form_layout, param_name, param_value)
            
            self._content_layout.addWidget(group)
            
        except Exception as e:
            print(f"Error in _create_param_control: {e}")
            import traceback
            traceback.print_exc()
    
    def _create_weight_control(self, form_layout, param_name, param_value):
        """创建权重参数控件（带滑块）"""
        try:
            slider = QSlider(Qt.Horizontal)
            slider.setRange(0, 100)
            slider.setValue(int(param_value * 100))
            
            spinbox = QDoubleSpinBox()
            spinbox.setRange(0, 1)
            spinbox.setSingleStep(0.01)
            spinbox.setDecimals(2)
            spinbox.setValue(param_value)
            
            # 使用默认参数来捕获当前值，避免闭包问题
            # 滑块改变时更新数值框
            def on_slider_changed(value, sb=spinbox):
                if not self._updating_controls:
                    self._updating_controls = True
                    try:
                        sb.blockSignals(True)
                        sb.setValue(value / 100.0)
                    finally:
                        sb.blockSignals(False)
                        self._updating_controls = False
            
            # 数值框改变时更新滑块
            # 使用默认参数捕获 param_name 和 slider 的当前值
            def on_spinbox_changed(value, sl=slider, name=param_name):
                if not self._updating_controls:
                    self._updating_controls = True
                    try:
                        sl.blockSignals(True)
                        sl.setValue(int(value * 100))
                    finally:
                        sl.blockSignals(False)
                        self._updating_controls = False
                    
                    # 应用到节点
                    self._on_float_param_changed(name, value)
            
            slider.valueChanged.connect(on_slider_changed)
            spinbox.valueChanged.connect(on_spinbox_changed)
            
            form_layout.addRow("权重:", spinbox)
            form_layout.addRow("滑块:", slider)
            
        except Exception as e:
            print(f"Error in _create_weight_control: {e}")
            import traceback
            traceback.print_exc()
    
    def _create_float_control(self, form_layout, param_name, param_value):
        """创建浮点数参数控件"""
        try:
            spinbox = QDoubleSpinBox()
            if param_name == "gamma":
                spinbox.setRange(0.1, 10)
                spinbox.setSingleStep(0.1)
            elif param_name == "sigma_x":
                spinbox.setRange(0, 10)
                spinbox.setSingleStep(0.5)
            
            spinbox.setDecimals(2)
            spinbox.setValue(param_value)
            
            # 使用functools.partial代替lambda
            from functools import partial
            callback = partial(self._on_float_param_changed, param_name)
            spinbox.valueChanged.connect(callback)
            
            form_layout.addRow("值:", spinbox)
            
        except Exception as e:
            print(f"Error in _create_float_control: {e}")
            import traceback
            traceback.print_exc()
    
    def _get_param_display_name(self, param_name):
        """获取参数的显示名称"""
        name_map = {
            "kernel_size": "高斯核大小",
            "sigma_x": "标准差 (Sigma)",
            "weight": "边缘叠加权重",
            "gamma": "Gamma 值"
        }
        return name_map.get(param_name, param_name)
    
    def _on_int_param_changed(self, param_name, value):
        """整数参数改变时的处理"""
        try:
            if self._current_node:
                self._current_node.set_parameters({param_name: value})
        except Exception as e:
            print(f"Error in _on_int_param_changed: {e}")
    
    def _on_float_param_changed(self, param_name, value):
        """浮点数参数改变时的处理"""
        try:
            if self._current_node:
                self._current_node.set_parameters({param_name: value})
        except Exception as e:
            print(f"Error in _on_float_param_changed: {e}")


class MainWindow(QMainWindow):
    """主窗口"""
    
    def __init__(self):
        super().__init__()
        
        # 图像数据
        self._original_image = None
        self._processed_image = None
        
        # 节点和连接
        self._nodes = []
        self._connections = []
        
        # 初始化UI
        self._init_ui()
        self._create_menu_bar()
        self._create_tool_bar()
        self._create_status_bar()
        
        # 设置窗口属性
        self.setWindowTitle("链式图像处理系统")
        self.setMinimumSize(1600, 900)
        self.resize(1600, 900)
        
        # 初始化默认节点
        self._init_default_nodes()
    
    def _init_ui(self):
        """初始化UI"""
        # 中央部件
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # 主布局
        main_layout = QHBoxLayout(central_widget)
        main_layout.setContentsMargins(5, 5, 5, 5)
        main_layout.setSpacing(5)
        
        # 左侧：图像显示区域
        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)
        left_layout.setContentsMargins(0, 0, 0, 0)
        
        # 原始图像标签
        original_group = QGroupBox("原始图像")
        original_layout = QVBoxLayout(original_group)
        self._original_label = ImageLabel("原始图像")
        original_layout.addWidget(self._original_label)
        left_layout.addWidget(original_group, 1)
        
        # 处理后图像标签
        processed_group = QGroupBox("处理后图像")
        processed_layout = QVBoxLayout(processed_group)
        self._processed_label = ImageLabel("处理后图像")
        processed_layout.addWidget(self._processed_label)
        left_layout.addWidget(processed_group, 1)
        
        # 中间：节点编辑器
        center_widget = QWidget()
        center_layout = QVBoxLayout(center_widget)
        center_layout.setContentsMargins(0, 0, 0, 0)
        
        # 节点编辑区域标题
        node_title = QLabel("节点编辑器")
        node_title.setFont(QFont("Microsoft YaHei", 12, QFont.Bold))
        node_title.setAlignment(Qt.AlignCenter)
        node_title.setStyleSheet("""
            QLabel {
                background-color: #2a2a2a;
                color: #eee;
                padding: 5px;
                border-radius: 3px;
            }
        """)
        center_layout.addWidget(node_title)
        
        # 创建图形场景和视图
        self._scene = NodeGraphicsScene()
        self._view = NodeGraphicsView(self._scene)
        
        # 连接信号
        self._view.item_selected.connect(self._on_node_selected)
        
        center_layout.addWidget(self._view)
        
        # 应用按钮
        apply_button = QPushButton("应用")
        apply_button.setFont(QFont("Microsoft YaHei", 12, QFont.Bold))
        apply_button.setMinimumHeight(40)
        apply_button.setStyleSheet("""
            QPushButton {
                background-color: #4a7c59;
                color: white;
                border: none;
                border-radius: 5px;
                padding: 10px;
            }
            QPushButton:hover {
                background-color: #5a9c69;
            }
            QPushButton:pressed {
                background-color: #3a6c49;
            }
        """)
        apply_button.clicked.connect(self._on_apply_clicked)
        center_layout.addWidget(apply_button)
        
        # 右侧：参数设置面板
        self._parameter_panel = ParameterPanel()
        
        # 使用分割器
        splitter = QSplitter(Qt.Horizontal)
        splitter.addWidget(left_widget)
        splitter.addWidget(center_widget)
        splitter.addWidget(self._parameter_panel)
        
        # 设置初始大小比例
        splitter.setSizes([500, 800, 300])
        
        main_layout.addWidget(splitter)
        
        # 设置样式
        central_widget.setStyleSheet("""
            QWidget {
                background-color: #1a1a1a;
            }
            QGroupBox {
                color: #eee;
                border: 1px solid #333;
                border-radius: 5px;
                margin-top: 10px;
                padding-top: 10px;
                font-weight: bold;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px;
            }
        """)
    
    def _create_menu_bar(self):
        """创建菜单栏"""
        from functools import partial
        
        menu_bar = self.menuBar()
        
        # 文件菜单
        file_menu = menu_bar.addMenu("文件(&F)")
        
        # 打开图像动作
        open_action = QAction("打开图像(&O)", self)
        open_action.setShortcut("Ctrl+O")
        open_action.triggered.connect(self._on_open_image)
        file_menu.addAction(open_action)
        
        # 保存图像动作
        save_action = QAction("保存处理后图像(&S)", self)
        save_action.setShortcut("Ctrl+S")
        save_action.triggered.connect(self._on_save_image)
        file_menu.addAction(save_action)
        
        file_menu.addSeparator()
        
        # 退出动作
        exit_action = QAction("退出(&X)", self)
        exit_action.setShortcut("Ctrl+Q")
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)
        
        # 编辑菜单
        edit_menu = menu_bar.addMenu("编辑(&E)")
        
        # 添加节点菜单
        add_node_menu = edit_menu.addMenu("添加节点(&A)")
        
        # 添加高斯滤波节点
        add_gaussian_action = QAction("高斯滤波(&G)", self)
        add_gaussian_action.triggered.connect(partial(self._add_node, "gaussian_blur"))
        add_node_menu.addAction(add_gaussian_action)
        
        # 添加边缘增强节点
        add_sobel_action = QAction("边缘增强(&E)", self)
        add_sobel_action.triggered.connect(partial(self._add_node, "sobel_edge_enhancement"))
        add_node_menu.addAction(add_sobel_action)
        
        # 添加Gamma变换节点
        add_gamma_action = QAction("Gamma变换(&T)", self)
        add_gamma_action.triggered.connect(partial(self._add_node, "gamma_correction"))
        add_node_menu.addAction(add_gamma_action)
        
        edit_menu.addSeparator()
        
        # 删除选中节点
        delete_action = QAction("删除选中节点(&D)", self)
        delete_action.setShortcut("Delete")
        delete_action.triggered.connect(self._on_delete_selected)
        edit_menu.addAction(delete_action)
        
        # 帮助菜单
        help_menu = menu_bar.addMenu("帮助(&H)")
        
        about_action = QAction("关于(&A)", self)
        about_action.triggered.connect(self._on_about)
        help_menu.addAction(about_action)
    
    def _create_tool_bar(self):
        """创建工具栏"""
        from functools import partial
        
        tool_bar = self.addToolBar("主要工具")
        tool_bar.setMovable(False)
        
        # 添加节点按钮
        add_gaussian_btn = QPushButton("高斯滤波")
        add_gaussian_btn.clicked.connect(partial(self._add_node, "gaussian_blur"))
        tool_bar.addWidget(add_gaussian_btn)
        
        add_sobel_btn = QPushButton("边缘增强")
        add_sobel_btn.clicked.connect(partial(self._add_node, "sobel_edge_enhancement"))
        tool_bar.addWidget(add_sobel_btn)
        
        add_gamma_btn = QPushButton("Gamma变换")
        add_gamma_btn.clicked.connect(partial(self._add_node, "gamma_correction"))
        tool_bar.addWidget(add_gamma_btn)
        
        tool_bar.addSeparator()
        
        # 应用按钮
        apply_btn = QPushButton("应用处理")
        apply_btn.setStyleSheet("""
            QPushButton {
                background-color: #4a7c59;
                color: white;
                padding: 5px 15px;
                border-radius: 3px;
            }
            QPushButton:hover {
                background-color: #5a9c69;
            }
        """)
        apply_btn.clicked.connect(self._on_apply_clicked)
        tool_bar.addWidget(apply_btn)
    
    def _create_status_bar(self):
        """创建状态栏"""
        self.statusBar = QStatusBar()
        self.setStatusBar(self.statusBar)
        self.statusBar.showMessage("就绪 - 请加载图像并配置处理节点")
    
    def _init_default_nodes(self):
        """初始化默认节点"""
        try:
            # 创建三个默认节点，按照默认处理顺序：高斯滤波 -> 边缘增强 -> Gamma变换
            # 注意：在初始化阶段，视图可能还没有完全准备好，所以直接使用固定位置
            
            # 高斯滤波节点
            gaussian_node = self._create_node_with_position("gaussian_blur", QPointF(-300, -50))
            
            # 边缘增强节点
            sobel_node = self._create_node_with_position("sobel_edge_enhancement", QPointF(-50, 0))
            
            # Gamma变换节点
            gamma_node = self._create_node_with_position("gamma_correction", QPointF(200, -50))
            
            # 连接节点
            # 高斯滤波 -> 边缘增强
            if gaussian_node and sobel_node:
                self._connect_nodes(gaussian_node, sobel_node)
            
            # 边缘增强 -> Gamma变换
            if sobel_node and gamma_node:
                self._connect_nodes(sobel_node, gamma_node)
                
        except Exception as e:
            print(f"Error in _init_default_nodes: {e}")
            import traceback
            traceback.print_exc()
    
    def _create_node_with_position(self, node_type, position):
        """创建节点并设置位置（用于初始化阶段）"""
        try:
            from nodes import create_node
            
            # 创建节点
            node = create_node(node_type, self._scene)
            
            if node:
                # 设置位置
                node.graphics_node.setPos(position)
                
                # 添加到列表
                self._nodes.append(node)
                self._scene.nodes.append(node)
                
                return node
            
            return None
            
        except Exception as e:
            print(f"Error in _create_node_with_position: {e}")
            import traceback
            traceback.print_exc()
            return None
    
    def _connect_nodes(self, start_node, end_node):
        """连接两个节点"""
        try:
            if start_node.outputs and end_node.inputs:
                connection = Connection(
                    start_socket=start_node.outputs[0],
                    end_socket=end_node.inputs[0]
                )
                self._scene.addItem(connection.graphics_connection)
                self._scene.connections.append(connection)
        except Exception as e:
            print(f"Error in _connect_nodes: {e}")
            import traceback
            traceback.print_exc()
    
    def _add_node(self, node_type):
        """添加节点"""
        try:
            from nodes import create_node
            
            # 获取视图中心位置（添加安全检查）
            view_center = QPointF(0, 0)
            try:
                if self._view and self._view.viewport():
                    view_center = self._view.mapToScene(self._view.viewport().rect().center())
            except Exception as e:
                print(f"Warning: Could not get view center: {e}")
            
            # 创建节点
            node = create_node(node_type, self._scene)
            
            if node:
                # 设置位置
                node.graphics_node.setPos(view_center)
                
                # 添加到列表
                self._nodes.append(node)
                self._scene.nodes.append(node)
                
                if hasattr(self, 'statusBar') and self.statusBar:
                    self.statusBar.showMessage(f"已添加节点: {node.NODE_NAME}")
                
                return node
            
            return None
            
        except Exception as e:
            print(f"Error in _add_node: {e}")
            import traceback
            traceback.print_exc()
            return None
    
    def _on_node_selected(self, node):
        """节点选中事件"""
        try:
            if node:
                self._parameter_panel.set_node(node)
                if hasattr(self, 'statusBar') and self.statusBar:
                    self.statusBar.showMessage(f"选中节点: {node.title}")
        except Exception as e:
            print(f"Error in _on_node_selected: {e}")
            import traceback
            traceback.print_exc()
    
    def _on_delete_selected(self):
        """删除选中的节点"""
        try:
            # 获取选中的图形项
            selected_items = self._scene.selectedItems()
            
            for item in selected_items:
                try:
                    if hasattr(item, 'node') and item.node:
                        # 删除节点
                        node = item.node
                        node.remove()
                        
                        # 从列表中移除
                        if node in self._nodes:
                            self._nodes.remove(node)
                        if node in self._scene.nodes:
                            self._scene.nodes.remove(node)
                        
                        if hasattr(self, 'statusBar') and self.statusBar:
                            self.statusBar.showMessage(f"已删除节点: {node.title}")
                    
                    elif hasattr(item, 'connection') and item.connection:
                        # 删除连接
                        connection = item.connection
                        connection.remove()
                        
                        if connection in self._scene.connections:
                            self._scene.connections.remove(connection)
                        
                        if hasattr(self, 'statusBar') and self.statusBar:
                            self.statusBar.showMessage("已删除连接")
                except Exception as e:
                    print(f"Error deleting item: {e}")
                    import traceback
                    traceback.print_exc()
            
            # 清除参数面板
            self._parameter_panel.set_node(None)
            
        except Exception as e:
            print(f"Error in _on_delete_selected: {e}")
            import traceback
            traceback.print_exc()
    
    def _on_open_image(self):
        """打开图像"""
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "选择图像文件",
            "",
            "图像文件 (*.png *.jpg *.jpeg *.bmp *.tiff);;所有文件 (*)"
        )
        
        if file_path:
            # 读取图像
            image = cv2.imread(file_path)
            
            if image is None:
                QMessageBox.critical(self, "错误", f"无法读取图像文件: {file_path}")
                return
            
            # 保存原始图像
            self._original_image = image
            
            # 显示原始图像
            self._original_label.set_image(image)
            
            # 清空处理后图像
            self._processed_image = None
            self._processed_label.set_image(None)
            
            self.statusBar.showMessage(f"已加载图像: {file_path}")
    
    def _on_save_image(self):
        """保存图像"""
        if self._processed_image is None:
            QMessageBox.warning(self, "提示", "没有处理后的图像可保存")
            return
        
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "保存图像",
            "",
            "PNG图像 (*.png);;JPEG图像 (*.jpg);;BMP图像 (*.bmp);;所有文件 (*)"
        )
        
        if file_path:
            # 保存图像
            cv2.imwrite(file_path, self._processed_image)
            self.statusBar.showMessage(f"图像已保存到: {file_path}")
    
    def _on_about(self):
        """显示关于对话框"""
        QMessageBox.about(
            self,
            "关于",
            "链式图像处理系统 v1.0\n\n"
            "支持以下图像处理算法：\n"
            "1. 高斯滤波 - 图像平滑\n"
            "2. Sobel边缘增强 - 边缘检测与叠加\n"
            "3. Gamma变换 - 亮度调整\n\n"
            "使用方法：\n"
            "- 拖拽节点调整位置\n"
            "- 从输出Socket拖拽到输入Socket创建连接\n"
            "- 选中节点后在右侧面板调整参数\n"
            "- 点击\"应用\"按钮执行处理"
        )
    
    def _on_apply_clicked(self):
        """应用按钮点击事件"""
        if self._original_image is None:
            QMessageBox.warning(self, "提示", "请先加载图像")
            return
        
        # 显示处理中状态
        self.statusBar.showMessage("正在处理图像...")
        QApplication.processEvents()
        
        try:
            # 执行链式处理
            self._processed_image = self._execute_chain_processing(self._original_image)
            
            # 显示处理后图像
            self._processed_label.set_image(self._processed_image)
            
            self.statusBar.showMessage("图像处理完成！")
            
        except Exception as e:
            QMessageBox.critical(self, "错误", f"处理图像时出错: {str(e)}")
            self.statusBar.showMessage("图像处理失败")
    
    def _execute_chain_processing(self, image):
        """执行链式图像处理"""
        # 复制图像
        result = image.copy()
        
        # 找到起始节点（没有输入连接的节点）
        start_nodes = []
        for node in self._scene.nodes:
            has_input_connection = False
            for socket in node.inputs:
                if socket.is_connected():
                    has_input_connection = True
                    break
            if not has_input_connection:
                start_nodes.append(node)
        
        # 如果没有起始节点，使用所有节点（按顺序处理）
        if not start_nodes:
            start_nodes = self._scene.nodes
        
        # 构建处理链（拓扑排序）
        processing_order = self._topological_sort()
        
        # 按顺序处理
        current_image = result
        
        # 创建节点到输出图像的映射
        node_outputs = {}
        
        # 初始化：起始节点的输入是原始图像
        for node in start_nodes:
            node_outputs[id(node)] = current_image
        
        # 按拓扑顺序处理每个节点
        for node in processing_order:
            # 获取输入图像
            input_image = None
            
            # 检查输入连接
            for socket in node.inputs:
                if socket.is_connected():
                    # 找到连接的输出节点
                    for connection in socket.connections:
                        start_node = connection.start_socket.node
                        if id(start_node) in node_outputs:
                            input_image = node_outputs[id(start_node)]
                            break
                
                if input_image is not None:
                    break
            
            # 如果没有输入连接，使用原始图像
            if input_image is None:
                input_image = current_image
            
            # 处理图像
            output_image = node.process(input_image)
            
            # 保存输出
            node_outputs[id(node)] = output_image
            
            # 更新当前图像（用于下一个节点）
            current_image = output_image
        
        # 找到结束节点（没有输出连接的节点）
        end_nodes = []
        for node in self._scene.nodes:
            has_output_connection = False
            for socket in node.outputs:
                if socket.is_connected():
                    has_output_connection = True
                    break
            if not has_output_connection:
                end_nodes.append(node)
        
        # 如果有结束节点，使用最后一个结束节点的输出
        if end_nodes:
            last_node = end_nodes[-1]
            if id(last_node) in node_outputs:
                current_image = node_outputs[id(last_node)]
        
        return current_image
    
    def _topological_sort(self):
        """对节点进行拓扑排序"""
        # 构建依赖图
        graph = {}
        in_degree = {}
        
        # 初始化
        for node in self._scene.nodes:
            graph[id(node)] = []
            in_degree[id(node)] = 0
        
        # 填充依赖关系
        for node in self._scene.nodes:
            for socket in node.outputs:
                for connection in socket.connections:
                    end_node = connection.end_socket.node
                    graph[id(node)].append(id(end_node))
                    in_degree[id(end_node)] += 1
        
        # 拓扑排序（Kahn算法）
        queue = []
        for node in self._scene.nodes:
            if in_degree[id(node)] == 0:
                queue.append(node)
        
        result = []
        while queue:
            node = queue.pop(0)
            result.append(node)
            
            for neighbor_id in graph[id(node)]:
                in_degree[neighbor_id] -= 1
                if in_degree[neighbor_id] == 0:
                    # 找到对应的节点
                    for n in self._scene.nodes:
                        if id(n) == neighbor_id:
                            queue.append(n)
                            break
        
        return result


def main():
    """主函数"""
    app = QApplication(sys.argv)
    
    # 设置应用样式
    app.setStyle("Fusion")
    
    # 创建主窗口
    window = MainWindow()
    window.show()
    
    # 运行事件循环
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
