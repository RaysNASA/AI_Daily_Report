from PyQt6.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
                             QPushButton, QLabel, QStackedWidget, QMessageBox,
                             QStatusBar, QMenuBar, QMenu, QDialog, QLineEdit,
                             QTextEdit, QTableWidget, QTableWidgetItem, QHeaderView,
                             QComboBox, QListWidget, QListWidgetItem, QToolBar,
                             QSplitter, QFrame, QCalendarWidget, QTextBrowser)
from PyQt6.QtCore import Qt, QTimer, pyqtSignal, QSize
from PyQt6.QtGui import QAction, QIcon, QFont, QColor, QPalette

import logging
from datetime import datetime
import threading
import json
import os

from app.models.database import Database, Contact, DailyReport
from app.services.ai_service import ai_service
from app.utils.helpers import format_date_chinese, get_today_chinese

logger = logging.getLogger(__name__)

class MainWindow(QMainWindow):
    """主窗口类"""
    
    def __init__(self):
        super().__init__()
        self.db = Database()
        self.current_report_id = None
        self.auto_save_timer = None
        self.unsaved_changes = False
        
        self.init_ui()
        self.init_menu()
        self.init_timers()
        self.load_contacts()
        self.load_today_report()
        
        logger.info("应用启动成功")
    
    def init_ui(self):
        """初始化UI"""
        self.setWindowTitle("AI工作日报")
        self.setMinimumSize(1024, 768)
        self.resize(1280, 800)
        
        # 创建中央部件
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # 主布局
        main_layout = QHBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        
        # 左侧导航栏
        nav_widget = self.create_navigation()
        nav_widget.setFixedWidth(200)
        main_layout.addWidget(nav_widget)
        
        # 右侧内容区
        self.content_stack = QStackedWidget()
        main_layout.addWidget(self.content_stack, 1)
        
        # 创建各个页面
        self.contact_page = self.create_contact_page()
        self.editor_page = self.create_editor_page()
        self.history_page = self.create_history_page()
        self.settings_page = self.create_settings_page()
        
        self.content_stack.addWidget(self.contact_page)    # 0: 通讯录
        self.content_stack.addWidget(self.editor_page)     # 1: 日报编辑
        self.content_stack.addWidget(self.history_page)    # 2: 历史记录
        self.content_stack.addWidget(self.settings_page)   # 3: 设置
        
        # 状态栏
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("就绪")
    
    def create_navigation(self) -> QWidget:
        """创建导航栏"""
        nav_widget = QWidget()
        nav_layout = QVBoxLayout(nav_widget)
        nav_layout.setContentsMargins(10, 20, 10, 10)
        nav_layout.setSpacing(10)
        
        # 标题
        title_label = QLabel("AI工作日报")
        title_font = QFont()
        title_font.setPointSize(16)
        title_font.setBold(True)
        title_label.setFont(title_font)
        title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title_label.setStyleSheet("color: #409EFF; padding: 10px;")
        nav_layout.addWidget(title_label)
        
        # 导航按钮
        self.nav_buttons = {}
        
        btn_contacts = QPushButton("📋 通讯录管理")
        btn_contacts.setFixedHeight(45)
        btn_contacts.clicked.connect(lambda: self.switch_page(0))
        self.nav_buttons['contacts'] = btn_contacts
        nav_layout.addWidget(btn_contacts)
        
        btn_editor = QPushButton("✏️ 日报编辑")
        btn_editor.setFixedHeight(45)
        btn_editor.clicked.connect(lambda: self.switch_page(1))
        self.nav_buttons['editor'] = btn_editor
        nav_layout.addWidget(btn_editor)
        
        btn_history = QPushButton("📚 历史记录")
        btn_history.setFixedHeight(45)
        btn_history.clicked.connect(lambda: self.switch_page(2))
        self.nav_buttons['history'] = btn_history
        nav_layout.addWidget(btn_history)
        
        btn_settings = QPushButton("⚙️ 设置")
        btn_settings.setFixedHeight(45)
        btn_settings.clicked.connect(lambda: self.switch_page(3))
        self.nav_buttons['settings'] = btn_settings
        nav_layout.addWidget(btn_settings)
        
        nav_layout.addStretch()
        
        # 高亮编辑按钮
        btn_editor.setStyleSheet("""
            QPushButton {
                background-color: #409EFF;
                color: white;
                border: none;
                border-radius: 5px;
                font-size: 14px;
            }
            QPushButton:hover {
                background-color: #66b1ff;
            }
        """)
        
        return nav_widget
    
    def create_contact_page(self) -> QWidget:
        """创建通讯录页面"""
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(15)
        
        # 标题
        title = QLabel("通讯录管理")
        title_font = QFont()
        title_font.setPointSize(18)
        title_font.setBold(True)
        title.setFont(title_font)
        layout.addWidget(title)
        
        # 工具栏
        toolbar = QFrame()
        toolbar.setFrameShape(QFrame.Shape.StyledPanel)
        toolbar_layout = QHBoxLayout(toolbar)
        toolbar_layout.setContentsMargins(10, 10, 10, 10)
        
        self.contact_search = QLineEdit()
        self.contact_search.setPlaceholderText("搜索姓名或岗位...")
        self.contact_search.setFixedHeight(35)
        self.contact_search.textChanged.connect(self.search_contacts)
        toolbar_layout.addWidget(self.contact_search)
        
        btn_add = QPushButton("➕ 添加联系人")
        btn_add.setFixedSize(120, 35)
        btn_add.clicked.connect(self.show_add_contact_dialog)
        toolbar_layout.addWidget(btn_add)
        
        btn_refresh = QPushButton("🔄 刷新")
        btn_refresh.setFixedSize(80, 35)
        btn_refresh.clicked.connect(self.load_contacts)
        toolbar_layout.addWidget(btn_refresh)
        
        layout.addWidget(toolbar)
        
        # 通讯录表格
        self.contact_table = QTableWidget()
        self.contact_table.setColumnCount(4)
        self.contact_table.setHorizontalHeaderLabels(["ID", "姓名", "岗位", "操作"])
        self.contact_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        self.contact_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.contact_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        layout.addWidget(self.contact_table)
        
        return page
    
    def create_editor_page(self) -> QWidget:
        """创建日报编辑页面"""
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(15)
        
        # 标题
        title = QLabel("日报编辑")
        title_font = QFont()
        title_font.setPointSize(18)
        title_font.setBold(True)
        title.setFont(title_font)
        layout.addWidget(title)
        
        # 编辑器工具栏
        toolbar = QFrame()
        toolbar.setFrameShape(QFrame.Shape.StyledPanel)
        toolbar_layout = QHBoxLayout(toolbar)
        toolbar_layout.setContentsMargins(10, 10, 10, 10)
        toolbar_layout.setSpacing(10)
        
        # 日期选择
        date_label = QLabel("日期:")
        toolbar_layout.addWidget(date_label)
        
        self.date_input = QLineEdit()
        self.date_input.setFixedSize(150, 35)
        self.date_input.setPlaceholderText("xxxx年xx月xx日")
        self.date_input.setText(get_today_chinese())
        toolbar_layout.addWidget(self.date_input)
        
        # 汇报人选择
        reporter_label = QLabel("汇报人:")
        toolbar_layout.addWidget(reporter_label)
        
        self.reporter_combo = QComboBox()
        self.reporter_combo.setFixedSize(200, 35)
        self.reporter_combo.currentIndexChanged.connect(self.on_reporter_changed)
        toolbar_layout.addWidget(self.reporter_combo)
        
        toolbar_layout.addStretch()
        
        # 保存按钮
        btn_save = QPushButton("💾 保存")
        btn_save.setFixedSize(100, 35)
        btn_save.clicked.connect(self.save_report)
        toolbar_layout.addWidget(btn_save)
        
        # AI优化按钮
        btn_ai = QPushButton("✨ AI优化")
        btn_ai.setFixedSize(120, 35)
        btn_ai.setStyleSheet("""
            QPushButton {
                background-color: #67C23A;
                color: white;
                border: none;
                border-radius: 5px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #85ce61;
            }
        """)
        btn_ai.clicked.connect(self.optimize_with_ai)
        toolbar_layout.addWidget(btn_ai)
        
        layout.addWidget(toolbar)
        
        # 文本编辑器
        editor_frame = QFrame()
        editor_frame.setFrameShape(QFrame.Shape.StyledPanel)
        editor_layout = QVBoxLayout(editor_frame)
        editor_layout.setContentsMargins(10, 10, 10, 10)
        
        # 格式工具栏
        format_toolbar = QFrame()
        format_toolbar_layout = QHBoxLayout(format_toolbar)
        format_toolbar_layout.setContentsMargins(5, 5, 5, 5)
        format_toolbar_layout.setSpacing(5)
        
        btn_bold = QPushButton("B")
        btn_bold.setFixedSize(30, 30)
        btn_bold.setFont(QFont("", -1, QFont.Weight.Bold))
        btn_bold.clicked.connect(lambda: self.apply_format("bold"))
        format_toolbar_layout.addWidget(btn_bold)
        
        btn_italic = QPushButton("I")
        btn_italic.setFixedSize(30, 30)
        italic_font = QFont()
        italic_font.setItalic(True)
        btn_italic.setFont(italic_font)
        btn_italic.clicked.connect(lambda: self.apply_format("italic"))
        format_toolbar_layout.addWidget(btn_italic)
        
        btn_underline = QPushButton("U")
        btn_underline.setFixedSize(30, 30)
        underline_font = QFont()
        underline_font.setUnderline(True)
        btn_underline.setFont(underline_font)
        btn_underline.clicked.connect(lambda: self.apply_format("underline"))
        format_toolbar_layout.addWidget(btn_underline)
        
        format_toolbar_layout.addSpacing(10)
        
        btn_list = QPushButton("• 列表")
        btn_list.setFixedSize(60, 30)
        btn_list.clicked.connect(lambda: self.apply_format("list"))
        format_toolbar_layout.addWidget(btn_list)
        
        btn_ordered_list = QPushButton("1. 列表")
        btn_ordered_list.setFixedSize(70, 30)
        btn_ordered_list.clicked.connect(lambda: self.apply_format("ordered_list"))
        format_toolbar_layout.addWidget(btn_ordered_list)
        
        format_toolbar_layout.addStretch()
        
        editor_layout.addWidget(format_toolbar)
        
        # 编辑区域
        self.editor = QTextEdit()
        self.editor.setPlaceholderText("请在此输入工作日报内容...\n\n工作内容：\n- \n- \n\n明日计划：\n- ")
        self.editor.textChanged.connect(self.on_content_changed)
        editor_layout.addWidget(self.editor)
        
        layout.addWidget(editor_frame)
        
        # 状态提示
        self.editor_status = QLabel("已保存")
        self.editor_status.setStyleSheet("color: #67C23A;")
        layout.addWidget(self.editor_status)
        
        return page
    
    def create_history_page(self) -> QWidget:
        """创建历史记录页面"""
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(15)
        
        # 标题
        title = QLabel("历史记录")
        title_font = QFont()
        title_font.setPointSize(18)
        title_font.setBold(True)
        title.setFont(title_font)
        layout.addWidget(title)
        
        # 工具栏
        toolbar = QHBoxLayout()
        toolbar.setSpacing(10)
        
        self.history_search = QLineEdit()
        self.history_search.setPlaceholderText("搜索日报...")
        self.history_search.setFixedHeight(35)
        self.history_search.textChanged.connect(self.search_history)
        toolbar.addWidget(self.history_search)
        
        btn_refresh = QPushButton("🔄 刷新")
        btn_refresh.setFixedSize(80, 35)
        btn_refresh.clicked.connect(self.load_history)
        toolbar.addWidget(btn_refresh)
        
        layout.addLayout(toolbar)
        
        # 日报列表
        self.history_list = QListWidget()
        self.history_list.itemClicked.connect(self.on_history_item_clicked)
        layout.addWidget(self.history_list)
        
        return page
    
    def create_settings_page(self) -> QWidget:
        """创建设置页面"""
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(15)
        
        # 标题
        title = QLabel("设置")
        title_font = QFont()
        title_font.setPointSize(18)
        title_font.setBold(True)
        title.setFont(title_font)
        layout.addWidget(title)
        
        # API设置
        api_frame = QFrame()
        api_frame.setFrameShape(QFrame.Shape.StyledPanel)
        api_layout = QVBoxLayout(api_frame)
        api_layout.setContentsMargins(15, 15, 15, 15)
        api_layout.setSpacing(10)
        
        api_title = QLabel("AI API 设置")
        api_title_font = QFont()
        api_title_font.setPointSize(14)
        api_title_font.setBold(True)
        api_title.setFont(api_title_font)
        api_layout.addWidget(api_title)
        
        api_key_layout = QHBoxLayout()
        api_key_label = QLabel("API密钥:")
        api_key_layout.addWidget(api_key_label)
        
        self.api_key_input = QLineEdit()
        self.api_key_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.api_key_input.setPlaceholderText("请输入豆包AI API密钥...")
        self.api_key_input.setFixedHeight(35)
        self.load_api_key()
        api_key_layout.addWidget(self.api_key_input)
        
        btn_test = QPushButton("测试连接")
        btn_test.setFixedSize(100, 35)
        btn_test.clicked.connect(self.test_api_connection)
        api_key_layout.addWidget(btn_test)
        
        api_layout.addLayout(api_key_layout)
        
        api_hint = QLabel("提示: 请在火山引擎开放平台申请豆包AI API密钥")
        api_hint.setStyleSheet("color: #909399; font-size: 12px;")
        api_layout.addWidget(api_hint)
        
        layout.addWidget(api_frame)
        
        # 自动保存设置
        autosave_frame = QFrame()
        autosave_frame.setFrameShape(QFrame.Shape.StyledPanel)
        autosave_layout = QVBoxLayout(autosave_frame)
        autosave_layout.setContentsMargins(15, 15, 15, 15)
        autosave_layout.setSpacing(10)
        
        autosave_title = QLabel("自动保存设置")
        autosave_title_font = QFont()
        autosave_title_font.setPointSize(14)
        autosave_title_font.setBold(True)
        autosave_title.setFont(autosave_title_font)
        autosave_layout.addWidget(autosave_title)
        
        autosave_hint = QLabel("应用会自动每30秒保存一次日报内容，防止数据丢失")
        autosave_hint.setStyleSheet("color: #909399; font-size: 12px;")
        autosave_layout.addWidget(autosave_hint)
        
        layout.addWidget(autosave_frame)
        
        # 关于
        about_frame = QFrame()
        about_frame.setFrameShape(QFrame.Shape.StyledPanel)
        about_layout = QVBoxLayout(about_frame)
        about_layout.setContentsMargins(15, 15, 15, 15)
        about_layout.setSpacing(10)
        
        about_title = QLabel("关于")
        about_title_font = QFont()
        about_title_font.setPointSize(14)
        about_title_font.setBold(True)
        about_title.setFont(about_title_font)
        about_layout.addWidget(about_title)
        
        about_text = QLabel("AI工作日报 v1.0.0\n\n一款智能工作日报管理工具\n帮助您高效记录和整理工作内容")
        about_text.setStyleSheet("color: #606266;")
        about_layout.addWidget(about_text)
        
        layout.addWidget(about_frame)
        
        layout.addStretch()
        
        return page
    
    def init_menu(self):
        """初始化菜单"""
        menubar = self.menuBar()
        
        # 文件菜单
        file_menu = menubar.addMenu("文件")
        
        save_action = QAction("保存", self)
        save_action.setShortcut("Ctrl+S")
        save_action.triggered.connect(self.save_report)
        file_menu.addAction(save_action)
        
        file_menu.addSeparator()
        
        exit_action = QAction("退出", self)
        exit_action.setShortcut("Ctrl+Q")
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)
        
        # 帮助菜单
        help_menu = menubar.addMenu("帮助")
        
        about_action = QAction("关于", self)
        about_action.triggered.connect(self.show_about)
        help_menu.addAction(about_action)
    
    def init_timers(self):
        """初始化定时器"""
        # 自动保存定时器
        self.auto_save_timer = QTimer(self)
        self.auto_save_timer.timeout.connect(self.auto_save)
        self.auto_save_timer.start(30000)  # 30秒
    
    def switch_page(self, index: int):
        """切换页面"""
        self.content_stack.setCurrentIndex(index)
        
        # 更新导航按钮样式
        buttons = {
            0: 'contacts',
            1: 'editor', 
            2: 'history',
            3: 'settings'
        }
        
        for btn_index, btn_name in buttons.items():
            btn = self.nav_buttons[btn_name]
            if btn_index == index:
                btn.setStyleSheet("""
                    QPushButton {
                        background-color: #409EFF;
                        color: white;
                        border: none;
                        border-radius: 5px;
                        font-size: 14px;
                    }
                    QPushButton:hover {
                        background-color: #66b1ff;
                    }
                """)
            else:
                btn.setStyleSheet("""
                    QPushButton {
                        background-color: transparent;
                        color: #303133;
                        border: 1px solid #dcdfe6;
                        border-radius: 5px;
                        font-size: 14px;
                    }
                    QPushButton:hover {
                        background-color: #f5f7fa;
                    }
                """)
        
        if index == 2:  # 历史记录页面
            self.load_history()
    
    # ============ 通讯录相关方法 ============
    
    def load_contacts(self):
        """加载通讯录"""
        contacts = self.db.get_contacts()
        self.contact_table.setRowCount(len(contacts))
        
        for i, contact in enumerate(contacts):
            self.contact_table.setItem(i, 0, QTableWidgetItem(str(contact['id'])))
            self.contact_table.setItem(i, 1, QTableWidgetItem(contact['name']))
            self.contact_table.setItem(i, 2, QTableWidgetItem(contact['position'] or ''))
            
            # 操作按钮
            btn_widget = QWidget()
            btn_layout = QHBoxLayout(btn_widget)
            btn_layout.setContentsMargins(0, 0, 0, 0)
            
            btn_edit = QPushButton("编辑")
            btn_edit.setFixedSize(50, 25)
            btn_edit.clicked.connect(lambda checked, cid=contact['id']: self.edit_contact(cid))
            
            btn_delete = QPushButton("删除")
            btn_delete.setFixedSize(50, 25)
            btn_delete.clicked.connect(lambda checked, cid=contact['id']: self.delete_contact(cid))
            
            btn_layout.addWidget(btn_edit)
            btn_layout.addWidget(btn_delete)
            
            self.contact_table.setCellWidget(i, 3, btn_widget)
        
        # 更新下拉框
        self.reporter_combo.clear()
        self.reporter_combo.addItem("请选择汇报人...", None)
        for contact in contacts:
            self.reporter_combo.addItem(
                f"{contact['name']} ({contact['position'] or '未设置岗位'})",
                contact
            )
        
        self.status_bar.showMessage(f"已加载 {len(contacts)} 个联系人")
    
    def search_contacts(self, text: str):
        """搜索通讯录"""
        contacts = self.db.get_contacts(text)
        self.contact_table.setRowCount(len(contacts))
        
        for i, contact in enumerate(contacts):
            self.contact_table.setItem(i, 0, QTableWidgetItem(str(contact['id'])))
            self.contact_table.setItem(i, 1, QTableWidgetItem(contact['name']))
            self.contact_table.setItem(i, 2, QTableWidgetItem(contact['position'] or ''))
            
            btn_widget = QWidget()
            btn_layout = QHBoxLayout(btn_widget)
            btn_layout.setContentsMargins(0, 0, 0, 0)
            
            btn_edit = QPushButton("编辑")
            btn_edit.setFixedSize(50, 25)
            btn_edit.clicked.connect(lambda checked, cid=contact['id']: self.edit_contact(cid))
            
            btn_delete = QPushButton("删除")
            btn_delete.setFixedSize(50, 25)
            btn_delete.clicked.connect(lambda checked, cid=contact['id']: self.delete_contact(cid))
            
            btn_layout.addWidget(btn_edit)
            btn_layout.addWidget(btn_delete)
            
            self.contact_table.setCellWidget(i, 3, btn_widget)
    
    def show_add_contact_dialog(self):
        """显示添加联系人对话框"""
        dialog = ContactDialog(self)
        if dialog.exec():
            name, position = dialog.get_data()
            self.db.add_contact(name, position)
            self.load_contacts()
            QMessageBox.information(self, "成功", "联系人添加成功！")
    
    def edit_contact(self, contact_id: int):
        """编辑联系人"""
        contacts = self.db.get_contacts()
        contact = next((c for c in contacts if c['id'] == contact_id), None)
        
        if contact:
            dialog = ContactDialog(self, contact['name'], contact['position'])
            if dialog.exec():
                name, position = dialog.get_data()
                self.db.update_contact(contact_id, name, position)
                self.load_contacts()
                QMessageBox.information(self, "成功", "联系人更新成功！")
    
    def delete_contact(self, contact_id: int):
        """删除联系人"""
        reply = QMessageBox.question(
            self, "确认删除", "确定要删除该联系人吗？",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            self.db.delete_contact(contact_id)
            self.load_contacts()
            QMessageBox.information(self, "成功", "联系人已删除！")
    
    # ============ 日报编辑相关方法 ============
    
    def load_today_report(self):
        """加载今天的日报"""
        today = get_today_chinese()
        report = self.db.get_report_by_date(today)
        
        if report:
            self.current_report_id = report['id']
            self.date_input.setText(report['report_date'])
            
            # 设置汇报人
            if report['reporter_name']:
                for i in range(self.reporter_combo.count()):
                    data = self.reporter_combo.itemData(i)
                    if data and data['name'] == report['reporter_name']:
                        self.reporter_combo.setCurrentIndex(i)
                        break
            
            self.editor.setHtml(report['content'] or '')
        else:
            self.current_report_id = None
            self.date_input.setText(today)
            self.editor.clear()
        
        self.unsaved_changes = False
        self.update_editor_status()
    
    def on_reporter_changed(self, index: int):
        """汇报人选择变更"""
        contact = self.reporter_combo.currentData()
        
        if contact and index > 0:
            reporter_text = f"汇报人：{contact['name']} ({contact['position'] or '未设置岗位'})"
            
            # 获取当前编辑器内容
            cursor = self.editor.textCursor()
            cursor.movePosition(cursor.MoveOperation.Start)
            
            # 检查第一行是否已经有汇报人信息
            first_line = self.editor.document().findBlock(0).text()
            
            if first_line.startswith("汇报人："):
                # 替换第一行
                cursor.select(cursor.SelectionType.BlockUnderCursor)
                cursor.removeSelectedText()
                cursor.insertText(reporter_text)
            else:
                # 在开头插入
                cursor.insertText(reporter_text + "\n\n")
            
            self.on_content_changed()
    
    def on_content_changed(self):
        """内容变更"""
        self.unsaved_changes = True
        self.update_editor_status()
    
    def update_editor_status(self):
        """更新编辑器状态"""
        if self.unsaved_changes:
            self.editor_status.setText("未保存")
            self.editor_status.setStyleSheet("color: #E6A23C;")
        else:
            self.editor_status.setText("已保存")
            self.editor_status.setStyleSheet("color: #67C23A;")
    
    def apply_format(self, format_type: str):
        """应用文本格式"""
        cursor = self.editor.textCursor()
        
        if format_type == "bold":
            font = cursor.charFormat()
            font.setFontWeight(QFont.Weight.Bold if cursor.charFormat().fontWeight() != QFont.Weight.Bold else QFont.Weight.Normal)
            cursor.setCharFormat(font)
        elif format_type == "italic":
            font = cursor.charFormat()
            font.setFontItalic(not cursor.charFormat().fontItalic())
            cursor.setCharFormat(font)
        elif format_type == "underline":
            font = cursor.charFormat()
            font.setFontUnderline(not cursor.charFormat().fontUnderline())
            cursor.setCharFormat(font)
        elif format_type == "list":
            cursor.insertText("\n• ")
        elif format_type == "ordered_list":
            cursor.insertText("\n1. ")
        
        self.editor.setTextCursor(cursor)
        self.on_content_changed()
    
    def save_report(self):
        """保存日报"""
        date = self.date_input.text().strip()
        content = self.editor.toHtml()
        
        if not date:
            QMessageBox.warning(self, "警告", "请填写日期！")
            return
        
        contact = self.reporter_combo.currentData()
        reporter_name = contact['name'] if contact else ''
        reporter_position = contact['position'] if contact else ''
        
        if self.current_report_id:
            self.db.update_report(
                self.current_report_id,
                report_date=date,
                reporter_name=reporter_name,
                reporter_position=reporter_position,
                content=content
            )
        else:
            report = self.db.add_report(date, reporter_name, reporter_position, content)
            self.current_report_id = report.id
        
        self.unsaved_changes = False
        self.update_editor_status()
        self.status_bar.showMessage("日报已保存")
        QMessageBox.information(self, "成功", "日报保存成功！")
    
    def auto_save(self):
        """自动保存"""
        if self.unsaved_changes and self.current_report_id:
            date = self.date_input.text().strip()
            content = self.editor.toHtml()
            contact = self.reporter_combo.currentData()
            reporter_name = contact['name'] if contact else ''
            reporter_position = contact['position'] if contact else ''
            
            self.db.update_report(
                self.current_report_id,
                report_date=date,
                reporter_name=reporter_name,
                reporter_position=reporter_position,
                content=content
            )
            
            self.unsaved_changes = False
            self.update_editor_status()
            logger.info("日报自动保存成功")
    
    # ============ AI优化相关方法 ============
    
    def optimize_with_ai(self):
        """AI优化"""
        content = self.editor.toPlainText()
        
        if not content.strip():
            QMessageBox.warning(self, "警告", "请先输入日报内容！")
            return
        
        if not ai_service.is_configured():
            QMessageBox.warning(self, "警告", "请先在设置页面配置API密钥！")
            return
        
        # 显示加载状态
        self.status_bar.showMessage("AI正在优化中，请稍候...")
        self.editor_status.setText("AI优化中...")
        
        # 在后台线程中调用AI
        def ai_worker():
            success, result, error = ai_service.optimize_text(content)
            
            # 在主线程中更新UI
            self.editor_status.setText("AI优化完成")
            self.status_bar.showMessage("就绪")
            
            if success:
                self.show_ai_result(content, result)
            else:
                QMessageBox.critical(self, "AI优化失败", error)
        
        thread = threading.Thread(target=ai_worker, daemon=True)
        thread.start()
    
    def show_ai_result(self, original: str, optimized: str):
        """显示AI优化结果"""
        dialog = AIResultDialog(original, optimized, self)
        if dialog.exec():
            # 替换内容
            self.editor.setPlainText(dialog.get_selected_text())
            self.on_content_changed()
    
    # ============ 历史记录相关方法 ============
    
    def load_history(self):
        """加载历史记录"""
        reports = self.db.get_reports()
        self.history_list.clear()
        
        for report in reports:
            item = QListWidgetItem()
            
            # 显示标题
            title = f"{report['report_date']} - {report['reporter_name'] or '未设置汇报人'}"
            item.setText(title)
            item.setData(Qt.ItemDataRole.UserRole, report)
            
            self.history_list.addItem(item)
        
        self.status_bar.showMessage(f"已加载 {len(reports)} 条历史记录")
    
    def search_history(self, text: str):
        """搜索历史记录"""
        reports = self.db.get_reports(text)
        self.history_list.clear()
        
        for report in reports:
            item = QListWidgetItem()
            title = f"{report['report_date']} - {report['reporter_name'] or '未设置汇报人'}"
            item.setText(title)
            item.setData(Qt.ItemDataRole.UserRole, report)
            
            self.history_list.addItem(item)
    
    def on_history_item_clicked(self, item: QListWidgetItem):
        """点击历史记录"""
        report = item.data(Qt.ItemDataRole.UserRole)
        
        if report:
            # 切换到编辑页面
            self.switch_page(1)
            
            # 加载日报内容
            self.current_report_id = report['id']
            self.date_input.setText(report['report_date'])
            
            # 设置汇报人
            if report['reporter_name']:
                for i in range(self.reporter_combo.count()):
                    data = self.reporter_combo.itemData(i)
                    if data and data['name'] == report['reporter_name']:
                        self.reporter_combo.setCurrentIndex(i)
                        break
            
            self.editor.setHtml(report['content'] or '')
            self.unsaved_changes = False
            self.update_editor_status()
    
    # ============ 设置相关方法 ============
    
    def load_api_key(self):
        """加载API密钥"""
        config_path = os.path.join(os.environ.get('APPDATA', '.'), 'AIWorkDaily', 'config.json')
        
        if os.path.exists(config_path):
            try:
                with open(config_path, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                    if config.get('api_key'):
                        self.api_key_input.setText(config['api_key'])
                        ai_service.set_api_key(config['api_key'])
            except:
                pass
    
    def save_api_key(self):
        """保存API密钥"""
        api_key = self.api_key_input.text().strip()
        
        config_dir = os.path.join(os.environ.get('APPDATA', '.'), 'AIWorkDaily')
        os.makedirs(config_dir, exist_ok=True)
        
        config_path = os.path.join(config_dir, 'config.json')
        
        try:
            config = {}
            if os.path.exists(config_path):
                with open(config_path, 'r', encoding='utf-8') as f:
                    config = json.load(f)
            
            config['api_key'] = api_key
            
            with open(config_path, 'w', encoding='utf-8') as f:
                json.dump(config, f, ensure_ascii=False, indent=2)
            
            ai_service.set_api_key(api_key)
            return True
        except Exception as e:
            logger.error(f"保存API密钥失败: {e}")
            return False
    
    def test_api_connection(self):
        """测试API连接"""
        if not self.save_api_key():
            QMessageBox.critical(self, "错误", "保存API密钥失败！")
            return
        
        if not ai_service.is_configured():
            QMessageBox.warning(self, "警告", "请输入API密钥！")
            return
        
        self.status_bar.showMessage("正在测试连接...")
        
        def test_worker():
            success, result, error = ai_service.optimize_text("测试")
            
            self.status_bar.showMessage("就绪")
            
            if success:
                QMessageBox.information(self, "成功", "API连接测试成功！")
            else:
                QMessageBox.critical(self, "失败", f"API连接失败：{error}")
        
        thread = threading.Thread(target=test_worker, daemon=True)
        thread.start()
    
    # ============ 其他方法 ============
    
    def show_about(self):
        """显示关于"""
        QMessageBox.about(
            self, "关于 AI工作日报",
            "AI工作日报 v1.0.0\n\n"
            "一款智能工作日报管理工具\n"
            "帮助您高效记录和整理工作内容\n\n"
            "© 2024 AI Development Team"
        )
    
    def closeEvent(self, event):
        """关闭事件"""
        if self.unsaved_changes:
            reply = QMessageBox.question(
                self, "确认退出", "您有未保存的内容，确定要退出吗？",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            
            if reply == QMessageBox.StandardButton.Yes:
                # 自动保存
                if self.current_report_id:
                    self.auto_save()
                event.accept()
            else:
                event.ignore()
        else:
            event.accept()


class ContactDialog(QDialog):
    """联系人编辑对话框"""
    
    def __init__(self, parent=None, name: str = '', position: str = ''):
        super().__init__(parent)
        self.setWindowTitle("编辑联系人" if name else "添加联系人")
        self.setModal(True)
        self.resize(400, 200)
        
        layout = QVBoxLayout(self)
        layout.setSpacing(15)
        
        # 姓名
        name_layout = QHBoxLayout()
        name_layout.addWidget(QLabel("姓名:"))
        self.name_input = QLineEdit(name)
        self.name_input.setPlaceholderText("请输入姓名...")
        name_layout.addWidget(self.name_input)
        layout.addLayout(name_layout)
        
        # 岗位
        position_layout = QHBoxLayout()
        position_layout.addWidget(QLabel("岗位:"))
        self.position_input = QLineEdit(position)
        self.position_input.setPlaceholderText("请输入岗位名称...")
        position_layout.addWidget(self.position_input)
        layout.addLayout(position_layout)
        
        # 按钮
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        
        btn_ok = QPushButton("确定")
        btn_ok.setFixedSize(80, 30)
        btn_ok.clicked.connect(self.accept)
        btn_layout.addWidget(btn_ok)
        
        btn_cancel = QPushButton("取消")
        btn_cancel.setFixedSize(80, 30)
        btn_cancel.clicked.connect(self.reject)
        btn_layout.addWidget(btn_cancel)
        
        layout.addLayout(btn_layout)
    
    def get_data(self):
        """获取输入数据"""
        return self.name_input.text().strip(), self.position_input.text().strip()


class AIResultDialog(QDialog):
    """AI优化结果对话框"""
    
    def __init__(self, original: str, optimized: str, parent=None):
        super().__init__(parent)
        self.original = original
        self.optimized = optimized
        self.selected_text = optimized
        
        self.setWindowTitle("AI优化结果")
        self.setModal(True)
        self.resize(700, 600)
        
        layout = QVBoxLayout(self)
        layout.setSpacing(15)
        
        # 标题
        title = QLabel("AI优化结果")
        title_font = QFont()
        title_font.setPointSize(16)
        title_font.setBold(True)
        title.setFont(title_font)
        layout.addWidget(title)
        
        # 分割视图
        splitter = QSplitter(Qt.Orientation.Horizontal)
        
        # 原文
        original_frame = QFrame()
        original_frame.setFrameShape(QFrame.Shape.StyledPanel)
        original_layout = QVBoxLayout(original_frame)
        
        original_label = QLabel("原文:")
        original_label.setStyleSheet("font-weight: bold;")
        original_layout.addWidget(original_label)
        
        original_browser = QTextBrowser()
        original_browser.setPlainText(original)
        original_layout.addWidget(original_browser)
        
        splitter.addWidget(original_frame)
        
        # 优化结果
        optimized_frame = QFrame()
        optimized_frame.setFrameShape(QFrame.Shape.StyledPanel)
        optimized_layout = QVBoxLayout(optimized_frame)
        
        optimized_label = QLabel("优化结果:")
        optimized_label.setStyleSheet("font-weight: bold;")
        optimized_layout.addWidget(optimized_label)
        
        self.optimized_browser = QTextBrowser()
        self.optimized_browser.setPlainText(optimized)
        self.optimized_browser.textChanged.connect(self.on_optimized_changed)
        optimized_layout.addWidget(self.optimized_browser)
        
        splitter.addWidget(optimized_frame)
        
        layout.addWidget(splitter)
        
        # 按钮
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        
        btn_replace = QPushButton("替换原文")
        btn_replace.setFixedSize(100, 35)
        btn_replace.setStyleSheet("""
            QPushButton {
                background-color: #409EFF;
                color: white;
                border: none;
                border-radius: 5px;
            }
        """)
        btn_replace.clicked.connect(self.accept)
        btn_layout.addWidget(btn_replace)
        
        btn_cancel = QPushButton("取消")
        btn_cancel.setFixedSize(80, 35)
        btn_cancel.clicked.connect(self.reject)
        btn_layout.addWidget(btn_cancel)
        
        layout.addLayout(btn_layout)
    
    def on_optimized_changed(self):
        """优化结果变更"""
        self.selected_text = self.optimized_browser.toPlainText()
    
    def get_selected_text(self):
        """获取选中的文本"""
        return self.selected_text
