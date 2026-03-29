import sys
from PyQt5.QtWidgets import (QApplication, QWidget, QLabel, 
                             QDialog, QVBoxLayout, QTextEdit, 
                             QLineEdit, QPushButton)
from PyQt5.QtCore import Qt,QThread, pyqtSignal
from PyQt5.QtGui import QPixmap
import deepseek_agent

# 这里假设你已经实现了 agent_loop，从 deepseek_agent.py 中导入
class AgentWorker(QThread):
    """工作线程,用于执行agent_loop,避免阻塞UI"""
    finished = pyqtSignal(str)  # 发送最终回复
    error = pyqtSignal(str)     # 发送错误信息

    def __init__(self, user_input):
        super().__init__()
        self.user_input = user_input

    def run(self):
        try:
            reply = deepseek_agent.agent_loop(self.user_input)
            self.finished.emit(reply)
        except Exception as e:
            self.error.emit(str(e))


class PetWindow(QWidget):
    """桌宠主窗口：透明、无边框、显示图片"""
    def __init__(self):
        super().__init__()
        self.initUI()
        self.chat_dialog = None  # 用来保存聊天对话框实例
    
    def initUI(self):
        # 设置窗口属性：无边框、透明背景、始终置顶
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        
        # 显示角色图片
        self.label = QLabel(self)
        pixmap = QPixmap("pet.png")  # 请准备一张图片放在同目录下
        if pixmap.isNull():
            # 如果没有图片，用文字占位
            self.label.setText("🐱")
            self.label.setStyleSheet("font-size: 48px;")
            self.label.adjustSize()
        else:
            self.label.setPixmap(pixmap)
            self.label.resize(pixmap.size())
        self.resize(self.label.size())
        
        # 绑定鼠标点击事件
        self.label.mousePressEvent = self.on_click
    
    def on_click(self, event):
        # 如果对话框还没创建，就创建一个；否则显示它
        if self.chat_dialog is None:
            self.chat_dialog = ChatDialog(self)
        self.chat_dialog.show()
        self.chat_dialog.raise_()  # 置前

class ChatDialog(QDialog):
    """聊天对话框"""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("与桌宠聊天")
        self.resize(400, 300)
        
        # 创建布局
        layout = QVBoxLayout()
        
        # 文本显示区（只读）
        self.display = QTextEdit()
        self.display.setReadOnly(True)
        layout.addWidget(self.display)
        
        # 输入区 + 发送按钮
        self.input = QLineEdit()
        self.send_btn = QPushButton("发送")
        layout.addWidget(self.input)
        layout.addWidget(self.send_btn)
        
        self.setLayout(layout)
        
        # 绑定发送事件
        self.send_btn.clicked.connect(self.on_send)
        self.input.returnPressed.connect(self.on_send)  # 回车发送

        self.worker = None
    
    def on_send(self):
        user_text = self.input.text().strip()
        if not user_text:
            return
        # 显示用户消息
        self.display.append(f"<b>你:</b> {user_text}")
        self.input.clear()
        # 禁用输入框和按钮，防止重复发送
        self.input.setEnabled(False)
        self.send_btn.setEnabled(False)

        # 创建并启动工作线程
        self.worker = AgentWorker(user_text)
        self.worker.finished.connect(self.on_reply_received)
        self.worker.error.connect(self.on_error)
        self.worker.start()

    def on_reply_received(self, reply):
        self.display.append(f"<b>pet:</b> {reply}")
        # 恢复界面
        self.input.setEnabled(True)
        self.send_btn.setEnabled(True)
        self.worker = None  # 清理线程引用
        
        # 自动滚动到底部
        self.display.verticalScrollBar().setValue(
            self.display.verticalScrollBar().maximum()
        )

    def on_error(self, error_msg):
        self.display.append(f"<b>错误:</b> {error_msg}")
        self.input.setEnabled(True)
        self.send_btn.setEnabled(True)
        self.worker = None


if __name__ == "__main__":
    app = QApplication(sys.argv)
    pet = PetWindow()
    pet.show()
    sys.exit(app.exec_())