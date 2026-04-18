from PyQt5.QtWidgets import (
    QGraphicsItem, QGraphicsRectItem, QGraphicsPathItem,
    QGraphicsSceneMouseEvent, QGraphicsSceneHoverEvent,
    QStyle
)
from PyQt5.QtCore import Qt, QPointF, QRectF, pyqtSignal, QObject
from PyQt5.QtGui import (
    QPainter, QPainterPath, QColor, QPen, QBrush, QFont,
    QLinearGradient
)
from enum import Enum


class SocketType(Enum):
    INPUT = 1
    OUTPUT = 2


class SocketPosition(Enum):
    LEFT = 1
    RIGHT = 2


class SocketSignal(QObject):
    """Socket信号类"""
    connection_changed = pyqtSignal(object)  # 参数为Socket对象


class Socket:
    """节点连接点类"""
    
    def __init__(self, node, socket_type=SocketType.INPUT, index=0, position=SocketPosition.LEFT):
        self.node = node
        self.socket_type = socket_type
        self.index = index
        self.position = position
        self.connections = []  # 连接到该Socket的Connection对象列表
        
        # 信号
        self.signals = SocketSignal()
        
        # 图形项
        self.graphics_socket = GraphicsSocket(self)
        
        # 设置父项为节点的图形项
        if self.node.graphics_node:
            self.graphics_socket.setParentItem(self.node.graphics_node)
        
        # 设置位置
        self.update_position()
    
    def update_position(self):
        """更新Socket的位置"""
        x, y = self.get_socket_position()
        self.graphics_socket.setPos(x, y)
    
    def get_socket_position(self):
        """获取Socket在节点坐标系中的位置"""
        node_width = self.node.width
        node_height = self.node.height
        
        # 根据类型和索引计算位置
        # 输入Socket在左侧，输出Socket在右侧
        if self.position == SocketPosition.LEFT:
            # 左侧Socket，垂直居中分布
            y = self.node.title_height + 20 + self.index * 30
            x = 0
        else:
            # 右侧Socket，垂直居中分布
            y = self.node.title_height + 20 + self.index * 30
            x = node_width
        
        return x, y
    
    def add_connection(self, connection):
        """添加连接"""
        if connection not in self.connections:
            self.connections.append(connection)
            self.signals.connection_changed.emit(self)
    
    def remove_connection(self, connection):
        """移除连接"""
        if connection in self.connections:
            self.connections.remove(connection)
            self.signals.connection_changed.emit(self)
    
    def is_connected(self):
        """检查是否有连接"""
        return len(self.connections) > 0


class GraphicsSocket(QGraphicsPathItem):
    """Socket的图形项"""
    
    RADIUS = 6.0
    OUTLINE_WIDTH = 1.0
    
    def __init__(self, socket):
        super().__init__()
        self.socket = socket
        
        # 设置标志
        self.setFlag(QGraphicsItem.ItemIsSelectable, False)
        self.setAcceptHoverEvents(True)
        
        # 设置Z值
        self.setZValue(10)
        
        # 颜色设置
        self._color = QColor("#FFFF7700")
        self._color_hover = QColor("#FF37A6FF")
        self._pen = QPen(self._color)
        self._pen.setWidthF(self.OUTLINE_WIDTH)
        self._pen_hover = QPen(self._color_hover)
        self._pen_hover.setWidthF(self.OUTLINE_WIDTH)
        self._brush = QBrush(self._color)
        self._brush_hover = QBrush(self._color_hover)
        
        # 悬停状态
        self._is_hovered = False
        
        # 创建路径
        self._create_path()
    
    def _create_path(self):
        """创建Socket的路径"""
        path = QPainterPath()
        path.addEllipse(
            -self.RADIUS, -self.RADIUS,
            self.RADIUS * 2, self.RADIUS * 2
        )
        self.setPath(path)
    
    def paint(self, painter, option, widget=None):
        """绘制Socket"""
        # 根据状态选择画笔和画刷
        if self._is_hovered:
            painter.setPen(self._pen_hover)
            painter.setBrush(self._brush_hover)
        else:
            painter.setPen(self._pen)
            painter.setBrush(self._brush)
        
        # 绘制路径
        painter.drawPath(self.path())
    
    def hoverEnterEvent(self, event: QGraphicsSceneHoverEvent):
        """悬停进入事件"""
        self._is_hovered = True
        self.update()
        super().hoverEnterEvent(event)
    
    def hoverLeaveEvent(self, event: QGraphicsSceneHoverEvent):
        """悬停离开事件"""
        self._is_hovered = False
        self.update()
        super().hoverLeaveEvent(event)


class Connection:
    """连接类"""
    
    def __init__(self, start_socket=None, end_socket=None):
        self.start_socket = start_socket
        self.end_socket = end_socket
        
        # 图形项
        self.graphics_connection = GraphicsConnection(self)
        
        # 连接Socket
        if start_socket:
            start_socket.add_connection(self)
        if end_socket:
            end_socket.add_connection(self)
        
        # 更新位置
        self.update_positions()
    
    def set_start_socket(self, socket):
        """设置起始Socket"""
        if self.start_socket:
            self.start_socket.remove_connection(self)
        self.start_socket = socket
        if socket:
            socket.add_connection(self)
        self.update_positions()
    
    def set_end_socket(self, socket):
        """设置结束Socket"""
        if self.end_socket:
            self.end_socket.remove_connection(self)
        self.end_socket = socket
        if socket:
            socket.add_connection(self)
        self.update_positions()
    
    def update_positions(self):
        """更新连接的位置"""
        # 获取起始点坐标
        if self.start_socket:
            start_pos = self.start_socket.graphics_socket.scenePos()
            self.graphics_connection.set_start(start_pos.x(), start_pos.y())
        
        # 获取结束点坐标
        if self.end_socket:
            end_pos = self.end_socket.graphics_socket.scenePos()
            self.graphics_connection.set_end(end_pos.x(), end_pos.y())
        
        # 更新路径
        self.graphics_connection.update_path()
    
    def remove(self):
        """移除连接"""
        if self.start_socket:
            self.start_socket.remove_connection(self)
        if self.end_socket:
            self.end_socket.remove_connection(self)
        
        # 从场景中移除
        if self.graphics_connection.scene():
            self.graphics_connection.scene().removeItem(self.graphics_connection)


class GraphicsConnection(QGraphicsPathItem):
    """连接的图形项"""
    
    OUTLINE_WIDTH = 2.0
    
    def __init__(self, connection):
        super().__init__()
        self.connection = connection
        
        # 起点和终点
        self._start_x = 0
        self._start_y = 0
        self._end_x = 0
        self._end_y = 0
        
        # 设置标志
        self.setFlag(QGraphicsItem.ItemIsSelectable, True)
        
        # 设置Z值
        self.setZValue(-1)
        
        # 颜色设置
        self._color = QColor("#00FF00")
        self._color_selected = QColor("#FF37A6FF")
        self._pen = QPen(self._color)
        self._pen.setWidthF(self.OUTLINE_WIDTH)
        self._pen.setStyle(Qt.SolidLine)
        self._pen.setCapStyle(Qt.RoundCap)
        self._pen.setJoinStyle(Qt.RoundJoin)
        self._pen_selected = QPen(self._color_selected)
        self._pen_selected.setWidthF(self.OUTLINE_WIDTH + 1)
        self._pen_selected.setStyle(Qt.SolidLine)
        self._pen_selected.setCapStyle(Qt.RoundCap)
        self._pen_selected.setJoinStyle(Qt.RoundJoin)
    
    def set_start(self, x, y):
        """设置起点"""
        self._start_x = x
        self._start_y = y
    
    def set_end(self, x, y):
        """设置终点"""
        self._end_x = x
        self._end_y = y
    
    def update_path(self):
        """更新路径"""
        # 使用贝塞尔曲线连接起点和终点
        path = QPainterPath()
        path.moveTo(self._start_x, self._start_y)
        
        # 计算控制点
        dx = self._end_x - self._start_x
        dy = self._end_y - self._start_y
        distance = max(abs(dx), abs(dy))
        control_point_offset = distance * 0.5
        
        # 创建贝塞尔曲线
        path.cubicTo(
            self._start_x + control_point_offset, self._start_y,
            self._end_x - control_point_offset, self._end_y,
            self._end_x, self._end_y
        )
        
        self.setPath(path)
    
    def paint(self, painter, option, widget=None):
        """绘制连接"""
        # 降低选择状态的影响
        option.state &= ~QStyle.State_Selected
        
        # 根据状态选择画笔
        if self.isSelected():
            painter.setPen(self._pen_selected)
        else:
            painter.setPen(self._pen)
        
        painter.setBrush(Qt.NoBrush)
        
        # 绘制路径
        painter.drawPath(self.path())
    
    def boundingRect(self):
        """返回边界矩形"""
        return QRectF(
            min(self._start_x, self._end_x) - self.OUTLINE_WIDTH,
            min(self._start_y, self._end_y) - self.OUTLINE_WIDTH,
            abs(self._end_x - self._start_x) + self.OUTLINE_WIDTH * 2,
            abs(self._end_y - self._start_y) + self.OUTLINE_WIDTH * 2
        ).normalized()


class NodeSignal(QObject):
    """Node信号类"""
    selected = pyqtSignal(object)  # 参数为Node对象
    position_changed = pyqtSignal(object)  # 参数为Node对象
    parameters_changed = pyqtSignal(object)  # 参数为Node对象


class Node:
    """节点基类"""
    
    # 节点类型标识
    NODE_TYPE = "base"
    NODE_NAME = "Base Node"
    
    def __init__(self, scene, title="Node"):
        self.scene = scene
        self.title = title
        
        # 节点尺寸
        self.width = 180
        self.height = 100
        self.title_height = 24
        self.edge_size = 10.0
        
        # 输入和输出Socket
        self.inputs = []
        self.outputs = []
        
        # 信号
        self.signals = NodeSignal()
        
        # 图形项
        self.graphics_node = GraphicsNode(self)
        
        # 添加到场景
        self.scene.addItem(self.graphics_node)
        
        # 初始化Socket
        self.init_sockets()
    
    def init_sockets(self):
        """初始化Socket，子类可以重写"""
        # 默认创建一个输入和一个输出
        self.add_input_socket()
        self.add_output_socket()
    
    def add_input_socket(self):
        """添加输入Socket"""
        socket = Socket(
            self,
            socket_type=SocketType.INPUT,
            index=len(self.inputs),
            position=SocketPosition.LEFT
        )
        self.inputs.append(socket)
        self.update_socket_positions()
        return socket
    
    def add_output_socket(self):
        """添加输出Socket"""
        socket = Socket(
            self,
            socket_type=SocketType.OUTPUT,
            index=len(self.outputs),
            position=SocketPosition.RIGHT
        )
        self.outputs.append(socket)
        self.update_socket_positions()
        return socket
    
    def update_socket_positions(self):
        """更新所有Socket的位置"""
        for socket in self.inputs:
            socket.update_position()
        for socket in self.outputs:
            socket.update_position()
    
    def get_parameters(self):
        """获取节点参数，子类应该重写"""
        return {}
    
    def set_parameters(self, params):
        """设置节点参数，子类应该重写"""
        pass
    
    def process(self, input_data):
        """处理输入数据，子类应该重写"""
        return input_data
    
    def get_connected_input_nodes(self):
        """获取连接到输入的所有节点"""
        connected_nodes = []
        for socket in self.inputs:
            for connection in socket.connections:
                # 找到连接的输出Socket
                if connection.start_socket != socket:
                    connected_nodes.append(connection.start_socket.node)
        return connected_nodes
    
    def get_connected_output_nodes(self):
        """获取连接到输出的所有节点"""
        connected_nodes = []
        for socket in self.outputs:
            for connection in socket.connections:
                # 找到连接的输入Socket
                if connection.end_socket != socket:
                    connected_nodes.append(connection.end_socket.node)
        return connected_nodes
    
    def remove(self):
        """移除节点及其所有连接"""
        # 移除所有连接
        for socket in self.inputs + self.outputs:
            for connection in list(socket.connections):
                connection.remove()
        
        # 从场景中移除
        if self.graphics_node.scene():
            self.graphics_node.scene().removeItem(self.graphics_node)


class GraphicsNode(QGraphicsItem):
    """节点的图形项"""
    
    def __init__(self, node):
        super().__init__()
        self.node = node
        
        # 设置标志
        self.setFlag(QGraphicsItem.ItemIsSelectable)
        self.setFlag(QGraphicsItem.ItemIsMovable)
        
        # 设置Z值
        self.setZValue(1)
        
        # 颜色设置
        self._title_color = Qt.white
        self._title_font = QFont("Microsoft YaHei", 10)
        self._title_font.setBold(True)
        
        # 背景颜色
        self._color = QColor("#E3212121")
        self._color_selected = QColor("#FFFFA637")
        self._color_title = QColor("#FF313131")
        
        # 画笔和画刷
        self._pen_default = QPen(self._color)
        self._pen_default.setWidthF(2.0)
        self._pen_selected = QPen(self._color_selected)
        self._pen_selected.setWidthF(2.0)
        self._brush_title = QBrush(self._color_title)
        self._brush_background = QBrush(self._color)
    
    def boundingRect(self):
        """返回边界矩形"""
        return QRectF(
            0,
            0,
            self.node.width,
            self.node.height
        ).normalized()
    
    def paint(self, painter, option, widget=None):
        """绘制节点"""
        # 降低选择状态的影响
        option.state &= ~QStyle.State_Selected
        
        # 绘制标题栏背景
        path_title = QPainterPath()
        path_title.setFillRule(Qt.WindingFill)
        path_title.addRoundedRect(
            0, 0,
            self.node.width, self.node.title_height,
            self.node.edge_size, self.node.edge_size
        )
        path_title.addRect(
            0, self.node.title_height - self.node.edge_size,
            self.node.edge_size, self.node.edge_size
        )
        path_title.addRect(
            self.node.width - self.node.edge_size, self.node.title_height - self.node.edge_size,
            self.node.edge_size, self.node.edge_size
        )
        painter.setPen(Qt.NoPen)
        painter.setBrush(self._brush_title)
        painter.drawPath(path_title.simplified())
        
        # 绘制内容区背景
        path_content = QPainterPath()
        path_content.setFillRule(Qt.WindingFill)
        path_content.addRoundedRect(
            0, self.node.title_height,
            self.node.width, self.node.height - self.node.title_height,
            self.node.edge_size, self.node.edge_size
        )
        path_content.addRect(
            0, self.node.title_height,
            self.node.edge_size, self.node.edge_size
        )
        path_content.addRect(
            self.node.width - self.node.edge_size, self.node.title_height,
            self.node.edge_size, self.node.edge_size
        )
        painter.setPen(Qt.NoPen)
        painter.setBrush(self._brush_background)
        painter.drawPath(path_content.simplified())
        
        # 绘制轮廓
        path_outline = QPainterPath()
        path_outline.addRoundedRect(
            0, 0,
            self.node.width, self.node.height,
            self.node.edge_size, self.node.edge_size
        )
        if self.isSelected():
            painter.setPen(self._pen_selected)
        else:
            painter.setPen(self._pen_default)
        painter.setBrush(Qt.NoBrush)
        painter.drawPath(path_outline.simplified())
        
        # 绘制标题
        painter.setPen(self._title_color)
        painter.setFont(self._title_font)
        title_rect = QRectF(
            0, 0,
            self.node.width, self.node.title_height
        )
        painter.drawText(title_rect, Qt.AlignCenter, self.node.title)
    
    def mouseMoveEvent(self, event: QGraphicsSceneMouseEvent):
        """鼠标移动事件"""
        super().mouseMoveEvent(event)
        
        # 更新连接位置
        for socket in self.node.inputs + self.node.outputs:
            for connection in socket.connections:
                connection.update_positions()
        
        # 发送位置改变信号
        self.node.signals.position_changed.emit(self.node)
    
    def mouseReleaseEvent(self, event: QGraphicsSceneMouseEvent):
        """鼠标释放事件"""
        super().mouseReleaseEvent(event)
        
        # 发送选中信号
        if self.isSelected():
            self.node.signals.selected.emit(self.node)
