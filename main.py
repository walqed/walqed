#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Instagram Auto-Registrator and Content Uploader
Автоматизированная система регистрации аккаунтов Instagram и загрузки контента
"""

import sys
import os
import logging
from PyQt5.QtWidgets import (QApplication, QMainWindow, QVBoxLayout, QHBoxLayout, 
                           QWidget, QPushButton, QLabel, QTextEdit, QTabWidget,
                           QSpinBox, QCheckBox, QFileDialog, QProgressBar,
                           QTableWidget, QTableWidgetItem, QGroupBox, QFormLayout,
                           QLineEdit, QComboBox)
from PyQt5.QtCore import QThread, pyqtSignal, QTimer
from PyQt5.QtGui import QFont, QIcon
import json
from datetime import datetime

from core.instagram_bot import InstagramBot
from core.config_manager import ConfigManager
from core.account_manager import AccountManager

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('instagram_bot.log', encoding='utf-8'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

class WorkerThread(QThread):
    """Поток для выполнения операций с Instagram"""
    
    progress_signal = pyqtSignal(str)
    finished_signal = pyqtSignal(dict)
    error_signal = pyqtSignal(str)
    
    def __init__(self, bot, operation, params=None):
        super().__init__()
        self.bot = bot
        self.operation = operation
        self.params = params or {}
        
    def run(self):
        try:
            if self.operation == "register":
                result = self.bot.register_account(**self.params)
            elif self.operation == "upload_content":
                result = self.bot.upload_content(**self.params)
            elif self.operation == "mass_register":
                result = self.bot.mass_register(**self.params)
            else:
                raise ValueError(f"Unknown operation: {self.operation}")
                
            self.finished_signal.emit(result)
            
        except Exception as e:
            logger.error(f"Error in worker thread: {e}")
            self.error_signal.emit(str(e))

class MainWindow(QMainWindow):
    """Главное окно приложения"""
    
    def __init__(self):
        super().__init__()
        self.config_manager = ConfigManager()
        self.account_manager = AccountManager()
        self.bot = None
        self.worker_thread = None
        
        self.init_ui()
        self.load_settings()
        
    def init_ui(self):
        """Инициализация пользовательского интерфейса"""
        self.setWindowTitle("Instagram Auto-Registrator & Content Uploader v1.0")
        self.setGeometry(100, 100, 1200, 800)
        
        # Центральный виджет
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # Основной layout
        main_layout = QVBoxLayout(central_widget)
        
        # Создание вкладок
        tabs = QTabWidget()
        main_layout.addWidget(tabs)
        
        # Вкладка регистрации
        self.create_registration_tab(tabs)
        
        # Вкладка загрузки контента
        self.create_upload_tab(tabs)
        
        # Вкладка настроек
        self.create_settings_tab(tabs)
        
        # Вкладка аккаунтов
        self.create_accounts_tab(tabs)
        
        # Статус бар
        self.statusBar().showMessage("Готов к работе")
        
        # Прогресс бар
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        main_layout.addWidget(self.progress_bar)
        
    def create_registration_tab(self, tabs):
        """Создание вкладки регистрации"""
        reg_widget = QWidget()
        reg_layout = QVBoxLayout(reg_widget)
        
        # Группа настроек регистрации
        reg_group = QGroupBox("Настройки регистрации")
        reg_form = QFormLayout(reg_group)
        
        self.reg_count = QSpinBox()
        self.reg_count.setRange(1, 100)
        self.reg_count.setValue(1)
        reg_form.addRow("Количество аккаунтов:", self.reg_count)
        
        self.use_vpn = QCheckBox("Использовать VPN")
        self.use_vpn.setChecked(True)
        reg_form.addRow(self.use_vpn)
        
        self.clear_data = QCheckBox("Очищать данные Instagram")
        self.clear_data.setChecked(True)
        reg_form.addRow(self.clear_data)
        
        self.upload_after_reg = QCheckBox("Загружать контент после регистрации")
        self.upload_after_reg.setChecked(True)
        reg_form.addRow(self.upload_after_reg)
        
        reg_layout.addWidget(reg_group)
        
        # Группа задержек
        delay_group = QGroupBox("Настройки задержек (секунды)")
        delay_form = QFormLayout(delay_group)
        
        self.min_delay = QSpinBox()
        self.min_delay.setRange(1, 60)
        self.min_delay.setValue(2)
        delay_form.addRow("Минимальная задержка:", self.min_delay)
        
        self.max_delay = QSpinBox()
        self.max_delay.setRange(1, 120)
        self.max_delay.setValue(5)
        delay_form.addRow("Максимальная задержка:", self.max_delay)
        
        self.click_duration_min = QSpinBox()
        self.click_duration_min.setRange(100, 2000)
        self.click_duration_min.setValue(150)
        delay_form.addRow("Мин. длительность клика (мс):", self.click_duration_min)
        
        self.click_duration_max = QSpinBox()
        self.click_duration_max.setRange(200, 3000)
        self.click_duration_max.setValue(300)
        delay_form.addRow("Макс. длительность клика (мс):", self.click_duration_max)
        
        reg_layout.addWidget(delay_group)
        
        # Кнопки управления
        button_layout = QHBoxLayout()
        
        self.start_reg_btn = QPushButton("Начать регистрацию")
        self.start_reg_btn.clicked.connect(self.start_registration)
        button_layout.addWidget(self.start_reg_btn)
        
        self.stop_btn = QPushButton("Остановить")
        self.stop_btn.clicked.connect(self.stop_operation)
        self.stop_btn.setEnabled(False)
        button_layout.addWidget(self.stop_btn)
        
        reg_layout.addLayout(button_layout)
        
        # Лог регистрации
        self.reg_log = QTextEdit()
        self.reg_log.setMaximumHeight(200)
        reg_layout.addWidget(QLabel("Лог регистрации:"))
        reg_layout.addWidget(self.reg_log)
        
        tabs.addTab(reg_widget, "Регистрация")
        
    def create_upload_tab(self, tabs):
        """Создание вкладки загрузки контента"""
        upload_widget = QWidget()
        upload_layout = QVBoxLayout(upload_widget)
        
        # Группа выбора аккаунтов
        account_group = QGroupBox("Выбор аккаунтов")
        account_layout = QVBoxLayout(account_group)
        
        self.account_combo = QComboBox()
        self.load_accounts_to_combo()
        account_layout.addWidget(QLabel("Выберите аккаунт:"))
        account_layout.addWidget(self.account_combo)
        
        upload_layout.addWidget(account_group)
        
        # Группа настроек контента
        content_group = QGroupBox("Настройки контента")
        content_form = QFormLayout(content_group)
        
        # Папка с видео
        video_layout = QHBoxLayout()
        self.video_folder = QLineEdit()
        video_browse_btn = QPushButton("Обзор")
        video_browse_btn.clicked.connect(self.browse_video_folder)
        video_layout.addWidget(self.video_folder)
        video_layout.addWidget(video_browse_btn)
        content_form.addRow("Папка с видео:", video_layout)
        
        # Папка с аватарками
        avatar_layout = QHBoxLayout()
        self.avatar_folder = QLineEdit()
        avatar_browse_btn = QPushButton("Обзор")
        avatar_browse_btn.clicked.connect(self.browse_avatar_folder)
        avatar_layout.addWidget(self.avatar_folder)
        avatar_layout.addWidget(avatar_browse_btn)
        content_form.addRow("Папка с аватарками:", avatar_layout)
        
        self.posts_count = QSpinBox()
        self.posts_count.setRange(1, 50)
        self.posts_count.setValue(1)
        content_form.addRow("Количество постов:", self.posts_count)
        
        upload_layout.addWidget(content_group)
        
        # Кнопки управления
        upload_button_layout = QHBoxLayout()
        
        self.start_upload_btn = QPushButton("Начать загрузку")
        self.start_upload_btn.clicked.connect(self.start_upload)
        upload_button_layout.addWidget(self.start_upload_btn)
        
        self.refresh_accounts_btn = QPushButton("Обновить аккаунты")
        self.refresh_accounts_btn.clicked.connect(self.load_accounts_to_combo)
        upload_button_layout.addWidget(self.refresh_accounts_btn)
        
        upload_layout.addLayout(upload_button_layout)
        
        # Лог загрузки
        self.upload_log = QTextEdit()
        self.upload_log.setMaximumHeight(200)
        upload_layout.addWidget(QLabel("Лог загрузки:"))
        upload_layout.addWidget(self.upload_log)
        
        tabs.addTab(upload_widget, "Загрузка контента")
        
    def create_settings_tab(self, tabs):
        """Создание вкладки настроек"""
        settings_widget = QWidget()
        settings_layout = QVBoxLayout(settings_widget)
        
        # Группа подключения к устройству
        device_group = QGroupBox("Подключение к устройству")
        device_form = QFormLayout(device_group)
        
        self.device_id = QLineEdit()
        device_form.addRow("ID устройства (ADB):", self.device_id)
        
        self.check_device_btn = QPushButton("Проверить подключение")
        self.check_device_btn.clicked.connect(self.check_device_connection)
        device_form.addRow(self.check_device_btn)
        
        settings_layout.addWidget(device_group)
        
        # Группа настроек VPN
        vpn_group = QGroupBox("Настройки VPN")
        vpn_form = QFormLayout(vpn_group)
        
        self.vpn_provider = QComboBox()
        self.vpn_provider.addItems(["NordVPN", "ExpressVPN", "Custom"])
        vpn_form.addRow("Провайдер VPN:", self.vpn_provider)
        
        self.vpn_config_path = QLineEdit()
        vpn_browse_btn = QPushButton("Обзор")
        vpn_browse_btn.clicked.connect(self.browse_vpn_config)
        vpn_config_layout = QHBoxLayout()
        vpn_config_layout.addWidget(self.vpn_config_path)
        vpn_config_layout.addWidget(vpn_browse_btn)
        vpn_form.addRow("Путь к конфигурации:", vpn_config_layout)
        
        settings_layout.addWidget(vpn_group)
        
        # Группа настроек API
        api_group = QGroupBox("Настройки API")
        api_form = QFormLayout(api_group)
        
        self.email_api_url = QLineEdit()
        api_form.addRow("URL API для email:", self.email_api_url)
        
        self.email_api_key = QLineEdit()
        self.email_api_key.setEchoMode(QLineEdit.Password)
        api_form.addRow("API ключ для email:", self.email_api_key)
        
        settings_layout.addWidget(api_group)
        
        # Кнопки сохранения
        save_btn = QPushButton("Сохранить настройки")
        save_btn.clicked.connect(self.save_settings)
        settings_layout.addWidget(save_btn)
        
        tabs.addTab(settings_widget, "Настройки")
        
    def create_accounts_tab(self, tabs):
        """Создание вкладки управления аккаунтами"""
        accounts_widget = QWidget()
        accounts_layout = QVBoxLayout(accounts_widget)
        
        # Таблица аккаунтов
        self.accounts_table = QTableWidget()
        self.accounts_table.setColumnCount(6)
        self.accounts_table.setHorizontalHeaderLabels([
            "Username", "Password", "Email", "Email Password", "Reels URL", "Created"
        ])
        accounts_layout.addWidget(self.accounts_table)
        
        # Кнопки управления аккаунтами
        accounts_button_layout = QHBoxLayout()
        
        refresh_btn = QPushButton("Обновить")
        refresh_btn.clicked.connect(self.load_accounts_table)
        accounts_button_layout.addWidget(refresh_btn)
        
        export_btn = QPushButton("Экспорт в JSON")
        export_btn.clicked.connect(self.export_accounts)
        accounts_button_layout.addWidget(export_btn)
        
        import_btn = QPushButton("Импорт из JSON")
        import_btn.clicked.connect(self.import_accounts)
        accounts_button_layout.addWidget(import_btn)
        
        delete_btn = QPushButton("Удалить выбранные")
        delete_btn.clicked.connect(self.delete_selected_accounts)
        accounts_button_layout.addWidget(delete_btn)
        
        accounts_layout.addLayout(accounts_button_layout)
        
        tabs.addTab(accounts_widget, "Аккаунты")
        
        # Загрузка аккаунтов при инициализации
        self.load_accounts_table()
        
    def check_device_connection(self):
        """Проверка подключения к устройству"""
        try:
            from core.adb_controller import ADBController
            adb = ADBController(self.device_id.text() or None)
            if adb.connect():
                self.statusBar().showMessage("Устройство подключено успешно")
                self.reg_log.append(f"[{datetime.now().strftime('%H:%M:%S')}] Устройство подключено")
            else:
                self.statusBar().showMessage("Ошибка подключения к устройству")
                self.reg_log.append(f"[{datetime.now().strftime('%H:%M:%S')}] Ошибка подключения")
        except Exception as e:
            self.statusBar().showMessage(f"Ошибка: {e}")
            self.reg_log.append(f"[{datetime.now().strftime('%H:%M:%S')}] Ошибка: {e}")
            
    def start_registration(self):
        """Запуск процесса регистрации"""
        if self.worker_thread and self.worker_thread.isRunning():
            return
            
        try:
            # Создание бота
            self.bot = InstagramBot(
                device_id=self.device_id.text() or None,
                use_vpn=self.use_vpn.isChecked(),
                clear_data=self.clear_data.isChecked(),
                config_manager=self.config_manager
            )
            
            # Параметры для регистрации
            params = {
                'count': self.reg_count.value(),
                'upload_content': self.upload_after_reg.isChecked(),
                'min_delay': self.min_delay.value(),
                'max_delay': self.max_delay.value(),
                'click_duration_min': self.click_duration_min.value(),
                'click_duration_max': self.click_duration_max.value(),
                'video_folder': self.video_folder.text(),
                'avatar_folder': self.avatar_folder.text()
            }
            
            # Запуск рабочего потока
            self.worker_thread = WorkerThread(self.bot, "mass_register", params)
            self.worker_thread.progress_signal.connect(self.update_progress)
            self.worker_thread.finished_signal.connect(self.registration_finished)
            self.worker_thread.error_signal.connect(self.handle_error)
            
            self.worker_thread.start()
            
            # Обновление UI
            self.start_reg_btn.setEnabled(False)
            self.stop_btn.setEnabled(True)
            self.progress_bar.setVisible(True)
            self.statusBar().showMessage("Регистрация запущена...")
            
        except Exception as e:
            self.handle_error(str(e))
            
    def start_upload(self):
        """Запуск загрузки контента"""
        if self.worker_thread and self.worker_thread.isRunning():
            return
            
        try:
            account_data = self.account_combo.currentData()
            if not account_data:
                self.handle_error("Выберите аккаунт для загрузки")
                return
                
            # Создание бота
            self.bot = InstagramBot(
                device_id=self.device_id.text() or None,
                use_vpn=False,  # Для загрузки VPN не нужен
                clear_data=False,
                config_manager=self.config_manager
            )
            
            # Параметры для загрузки
            params = {
                'account': account_data,
                'posts_count': self.posts_count.value(),
                'video_folder': self.video_folder.text(),
                'avatar_folder': self.avatar_folder.text()
            }
            
            # Запуск рабочего потока
            self.worker_thread = WorkerThread(self.bot, "upload_content", params)
            self.worker_thread.progress_signal.connect(self.update_upload_progress)
            self.worker_thread.finished_signal.connect(self.upload_finished)
            self.worker_thread.error_signal.connect(self.handle_error)
            
            self.worker_thread.start()
            
            # Обновление UI
            self.start_upload_btn.setEnabled(False)
            self.progress_bar.setVisible(True)
            self.statusBar().showMessage("Загрузка контента запущена...")
            
        except Exception as e:
            self.handle_error(str(e))
            
    def stop_operation(self):
        """Остановка текущей операции"""
        if self.worker_thread and self.worker_thread.isRunning():
            self.worker_thread.terminate()
            self.worker_thread.wait()
            
        self.start_reg_btn.setEnabled(True)
        self.start_upload_btn.setEnabled(True)
        self.stop_btn.setEnabled(False)
        self.progress_bar.setVisible(False)
        self.statusBar().showMessage("Операция остановлена")
        
    def update_progress(self, message):
        """Обновление прогресса регистрации"""
        timestamp = datetime.now().strftime('%H:%M:%S')
        self.reg_log.append(f"[{timestamp}] {message}")
        self.reg_log.verticalScrollBar().setValue(
            self.reg_log.verticalScrollBar().maximum()
        )
        
    def update_upload_progress(self, message):
        """Обновление прогресса загрузки"""
        timestamp = datetime.now().strftime('%H:%M:%S')
        self.upload_log.append(f"[{timestamp}] {message}")
        self.upload_log.verticalScrollBar().setValue(
            self.upload_log.verticalScrollBar().maximum()
        )
        
    def registration_finished(self, result):
        """Завершение регистрации"""
        self.start_reg_btn.setEnabled(True)
        self.stop_btn.setEnabled(False)
        self.progress_bar.setVisible(False)
        
        success_count = result.get('success_count', 0)
        failed_count = result.get('failed_count', 0)
        
        self.statusBar().showMessage(
            f"Регистрация завершена. Успешно: {success_count}, Ошибок: {failed_count}"
        )
        
        # Обновление таблицы аккаунтов
        self.load_accounts_table()
        self.load_accounts_to_combo()
        
    def upload_finished(self, result):
        """Завершение загрузки"""
        self.start_upload_btn.setEnabled(True)
        self.progress_bar.setVisible(False)
        
        success_count = result.get('success_count', 0)
        failed_count = result.get('failed_count', 0)
        
        self.statusBar().showMessage(
            f"Загрузка завершена. Успешно: {success_count}, Ошибок: {failed_count}"
        )
        
    def handle_error(self, error_message):
        """Обработка ошибок"""
        self.start_reg_btn.setEnabled(True)
        self.start_upload_btn.setEnabled(True)
        self.stop_btn.setEnabled(False)
        self.progress_bar.setVisible(False)
        
        self.statusBar().showMessage(f"Ошибка: {error_message}")
        self.reg_log.append(f"[{datetime.now().strftime('%H:%M:%S')}] ОШИБКА: {error_message}")
        self.upload_log.append(f"[{datetime.now().strftime('%H:%M:%S')}] ОШИБКА: {error_message}")
        
    def browse_video_folder(self):
        """Выбор папки с видео"""
        folder = QFileDialog.getExistingDirectory(self, "Выберите папку с видео")
        if folder:
            self.video_folder.setText(folder)
            
    def browse_avatar_folder(self):
        """Выбор папки с аватарками"""
        folder = QFileDialog.getExistingDirectory(self, "Выберите папку с аватарками")
        if folder:
            self.avatar_folder.setText(folder)
            
    def browse_vpn_config(self):
        """Выбор конфигурационного файла VPN"""
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Выберите конфигурацию VPN", "", "Config files (*.conf *.ovpn);;All files (*.*)"
        )
        if file_path:
            self.vpn_config_path.setText(file_path)
            
    def load_accounts_to_combo(self):
        """Загрузка аккаунтов в комбобокс"""
        self.account_combo.clear()
        accounts = self.account_manager.get_all_accounts()
        
        for account in accounts:
            display_text = f"{account['username']} ({account['email']})"
            self.account_combo.addItem(display_text, account)
            
    def load_accounts_table(self):
        """Загрузка аккаунтов в таблицу"""
        accounts = self.account_manager.get_all_accounts()
        
        self.accounts_table.setRowCount(len(accounts))
        
        for row, account in enumerate(accounts):
            self.accounts_table.setItem(row, 0, QTableWidgetItem(account.get('username', '')))
            self.accounts_table.setItem(row, 1, QTableWidgetItem(account.get('password', '')))
            self.accounts_table.setItem(row, 2, QTableWidgetItem(account.get('email', '')))
            self.accounts_table.setItem(row, 3, QTableWidgetItem(account.get('email_password', '')))
            self.accounts_table.setItem(row, 4, QTableWidgetItem(account.get('reels_url', '')))
            self.accounts_table.setItem(row, 5, QTableWidgetItem(account.get('created_at', '')))
            
        self.accounts_table.resizeColumnsToContents()
        
    def export_accounts(self):
        """Экспорт аккаунтов в JSON"""
        file_path, _ = QFileDialog.getSaveFileName(
            self, "Сохранить аккаунты", "accounts.json", "JSON files (*.json)"
        )
        if file_path:
            accounts = self.account_manager.get_all_accounts()
            try:
                with open(file_path, 'w', encoding='utf-8') as f:
                    json.dump(accounts, f, ensure_ascii=False, indent=2)
                self.statusBar().showMessage(f"Аккаунты экспортированы в {file_path}")
            except Exception as e:
                self.handle_error(f"Ошибка экспорта: {e}")
                
    def import_accounts(self):
        """Импорт аккаунтов из JSON"""
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Загрузить аккаунты", "", "JSON files (*.json)"
        )
        if file_path:
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    accounts = json.load(f)
                    
                for account in accounts:
                    self.account_manager.save_account(account)
                    
                self.load_accounts_table()
                self.load_accounts_to_combo()
                self.statusBar().showMessage(f"Импортировано {len(accounts)} аккаунтов")
            except Exception as e:
                self.handle_error(f"Ошибка импорта: {e}")
                
    def delete_selected_accounts(self):
        """Удаление выбранных аккаунтов"""
        selected_rows = set()
        for item in self.accounts_table.selectedItems():
            selected_rows.add(item.row())
            
        if not selected_rows:
            return
            
        # Получение username'ов для удаления
        usernames_to_delete = []
        for row in selected_rows:
            username_item = self.accounts_table.item(row, 0)
            if username_item:
                usernames_to_delete.append(username_item.text())
                
        # Удаление из базы данных
        for username in usernames_to_delete:
            self.account_manager.delete_account(username)
            
        # Обновление таблицы
        self.load_accounts_table()
        self.load_accounts_to_combo()
        
        self.statusBar().showMessage(f"Удалено {len(usernames_to_delete)} аккаунтов")
        
    def save_settings(self):
        """Сохранение настроек"""
        settings = {
            'device_id': self.device_id.text(),
            'vpn_provider': self.vpn_provider.currentText(),
            'vpn_config_path': self.vpn_config_path.text(),
            'email_api_url': self.email_api_url.text(),
            'email_api_key': self.email_api_key.text(),
            'video_folder': self.video_folder.text(),
            'avatar_folder': self.avatar_folder.text()
        }
        
        self.config_manager.save_settings(settings)
        self.statusBar().showMessage("Настройки сохранены")
        
    def load_settings(self):
        """Загрузка настроек"""
        settings = self.config_manager.load_settings()
        
        self.device_id.setText(settings.get('device_id', ''))
        self.vpn_provider.setCurrentText(settings.get('vpn_provider', 'NordVPN'))
        self.vpn_config_path.setText(settings.get('vpn_config_path', ''))
        self.email_api_url.setText(settings.get('email_api_url', ''))
        self.email_api_key.setText(settings.get('email_api_key', ''))
        self.video_folder.setText(settings.get('video_folder', ''))
        self.avatar_folder.setText(settings.get('avatar_folder', ''))

def main():
    """Главная функция"""
    app = QApplication(sys.argv)
    app.setApplicationName("Instagram Auto-Registrator")
    app.setApplicationVersion("1.0")
    
    # Создание главного окна
    window = MainWindow()
    window.show()
    
    # Запуск приложения
    sys.exit(app.exec_())

if __name__ == '__main__':
    main()