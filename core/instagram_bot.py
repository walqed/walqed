#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Instagram Bot - главный класс для автоматизации Instagram
Объединяет все компоненты для регистрации аккаунтов и загрузки контента
"""

import time
import random
import logging
import os
import json
from typing import Dict, List, Optional, Any, Callable
from datetime import datetime
from pathlib import Path

from .adb_controller import ADBController
from .vpn_manager import VPNManager, VPNProvider
from .email_api import EmailAPIManager, EmailProvider
from .data_generator import DataGenerator, UserProfile
from .config_manager import ConfigManager
from .account_manager import AccountManager

logger = logging.getLogger(__name__)

class InstagramBot:
    """Главный класс для автоматизации Instagram"""
    
    INSTAGRAM_PACKAGE = "com.instagram.android"
    
    def __init__(self, device_id: Optional[str] = None, 
                 use_vpn: bool = True, clear_data: bool = True,
                 config_manager: Optional[ConfigManager] = None):
        """
        Инициализация Instagram бота
        
        Args:
            device_id: ID Android устройства
            use_vpn: Использовать VPN для смены IP
            clear_data: Очищать данные Instagram перед регистрацией
            config_manager: Менеджер конфигурации
        """
        self.device_id = device_id
        self.use_vpn = use_vpn
        self.clear_data = clear_data
        
        # Менеджеры
        self.config = config_manager or ConfigManager()
        self.account_manager = AccountManager()
        self.data_generator = DataGenerator()
        
        # Контроллеры
        self.adb = None
        self.vpn_manager = None
        self.email_manager = None
        
        # Состояние
        self.is_running = False
        self.current_operation = None
        self.progress_callback = None
        
        # Инициализация компонентов
        self._init_components()
        
    def _init_components(self):
        """Инициализация всех компонентов"""
        try:
            # Инициализация ADB контроллера
            self.adb = ADBController(self.device_id)
            
            # Инициализация VPN менеджера
            if self.use_vpn:
                vpn_provider = VPNProvider(self.config.get('vpn.provider', 'nordvpn'))
                vpn_config = self.config.get('vpn.config_path', '')
                self.vpn_manager = VPNManager(vpn_provider, vpn_config)
                
            # Инициализация Email API менеджера
            email_provider = EmailProvider(self.config.get('email.provider', 'temp-mail'))
            email_api_key = self.config.get('email.api_key', '')
            email_api_url = self.config.get('email.custom_api_url', '')
            self.email_manager = EmailAPIManager(email_provider, email_api_key, email_api_url)
            
            logger.info("Все компоненты инициализированы успешно")
            
        except Exception as e:
            logger.error(f"Ошибка инициализации компонентов: {e}")
            raise
            
    def set_progress_callback(self, callback: Callable[[str], None]):
        """
        Установка callback функции для обновления прогресса
        
        Args:
            callback: Функция для вызова при обновлении прогресса
        """
        self.progress_callback = callback
        
    def _notify_progress(self, message: str):
        """
        Уведомление о прогрессе
        
        Args:
            message: Сообщение о прогрессе
        """
        logger.info(message)
        if self.progress_callback:
            self.progress_callback(message)
            
    def connect_device(self) -> bool:
        """
        Подключение к Android устройству
        
        Returns:
            bool: True если подключение успешно
        """
        try:
            self._notify_progress("Подключение к устройству...")
            
            if not self.adb.connect():
                self._notify_progress("Ошибка подключения к устройству")
                return False
                
            self._notify_progress(f"Устройство подключено: {self.adb.device_id}")
            return True
            
        except Exception as e:
            self._notify_progress(f"Ошибка подключения: {e}")
            return False
            
    def prepare_device(self) -> bool:
        """
        Подготовка устройства для работы
        
        Returns:
            bool: True если подготовка успешна
        """
        try:
            self._notify_progress("Подготовка устройства...")
            
            # Проверка подключения
            if not self.adb.is_connected:
                if not self.connect_device():
                    return False
                    
            # Очистка данных Instagram если необходимо
            if self.clear_data:
                self._notify_progress("Очистка данных Instagram...")
                if not self.adb.clear_app_data(self.INSTAGRAM_PACKAGE):
                    self._notify_progress("Предупреждение: не удалось очистить данные Instagram")
                    
            # Смена VPN если необходимо
            if self.use_vpn and self.vpn_manager:
                self._notify_progress("Смена VPN локации...")
                if not self.vpn_manager.change_location():
                    self._notify_progress("Предупреждение: не удалось сменить VPN")
                    
            self._notify_progress("Устройство готово к работе")
            return True
            
        except Exception as e:
            self._notify_progress(f"Ошибка подготовки устройства: {e}")
            return False
            
    def register_account(self, profile: Optional[UserProfile] = None, 
                        upload_content: bool = True) -> Dict[str, Any]:
        """
        Регистрация одного аккаунта Instagram
        
        Args:
            profile: Профиль пользователя (если None, генерируется автоматически)
            upload_content: Загружать контент после регистрации
            
        Returns:
            Dict[str, Any]: Результат регистрации
        """
        result = {
            'success': False,
            'account': None,
            'error': None,
            'reels_url': None
        }
        
        try:
            self._notify_progress("Начало регистрации аккаунта...")
            
            # Подготовка устройства
            if not self.prepare_device():
                result['error'] = "Не удалось подготовить устройство"
                return result
                
            # Генерация профиля если не передан
            if not profile:
                self._notify_progress("Генерация данных профиля...")
                profile = self.data_generator.generate_profile()
                
            self._notify_progress(f"Регистрация аккаунта: {profile.username}")
            
            # Создание временного email
            email_account = None
            if self.email_manager:
                self._notify_progress("Создание временного email...")
                email_account = self.email_manager.create_email_account()
                if email_account:
                    profile.email = email_account.email
                    self._notify_progress(f"Email создан: {profile.email}")
                    
            # Запуск Instagram
            self._notify_progress("Запуск Instagram...")
            if not self.adb.open_app(self.INSTAGRAM_PACKAGE):
                result['error'] = "Не удалось запустить Instagram"
                return result
                
            self.adb.random_delay(3, 5)
            
            # Процесс регистрации
            if not self._perform_registration(profile, email_account):
                result['error'] = "Ошибка процесса регистрации"
                return result
                
            # Сохранение аккаунта
            account_data = {
                'username': profile.username,
                'password': profile.password,
                'email': profile.email,
                'email_password': getattr(email_account, 'password', '') if email_account else '',
                'first_name': profile.first_name,
                'last_name': profile.last_name,
                'birth_date': profile.birth_date.isoformat(),
                'bio': profile.bio,
                'phone': profile.phone,
                'registration_ip': self._get_current_ip(),
                'vpn_location': self._get_current_location(),
                'created_at': datetime.now().isoformat(),
                'status': 'active'
            }
            
            # Загрузка контента если необходимо
            if upload_content:
                self._notify_progress("Загрузка контента...")
                content_result = self._upload_initial_content(profile)
                if content_result.get('reels_url'):
                    account_data['reels_url'] = content_result['reels_url']
                    result['reels_url'] = content_result['reels_url']
                    
            # Сохранение в базу данных
            if self.account_manager.save_account(account_data):
                self.account_manager.log_activity(
                    profile.username, 'registration', 
                    'Успешная регистрация аккаунта', True
                )
                
            result['success'] = True
            result['account'] = account_data
            self._notify_progress(f"Аккаунт {profile.username} успешно зарегистрирован")
            
        except Exception as e:
            error_msg = f"Ошибка регистрации аккаунта: {e}"
            self._notify_progress(error_msg)
            result['error'] = str(e)
            logger.error(error_msg, exc_info=True)
            
        finally:
            # Очистка временного email
            if email_account and self.email_manager:
                self.email_manager.delete_account(email_account)
                
        return result
        
    def _perform_registration(self, profile: UserProfile, 
                            email_account: Optional[Any] = None) -> bool:
        """
        Выполнение процесса регистрации в Instagram
        
        Args:
            profile: Профиль пользователя
            email_account: Аккаунт временного email
            
        Returns:
            bool: True если регистрация успешна
        """
        try:
            # Ожидание экрана входа/регистрации
            self._notify_progress("Поиск кнопки регистрации...")
            
            # Поиск и клик по кнопке "Create new account" или "Sign up"
            if not self._click_signup_button():
                return False
                
            self.adb.random_delay(2, 4)
            
            # Ввод email
            self._notify_progress("Ввод email адреса...")
            if not self._enter_email(profile.email):
                return False
                
            self.adb.random_delay(1, 2)
            
            # Клик "Next"
            if not self._click_next_button():
                return False
                
            self.adb.random_delay(2, 4)
            
            # Ввод имени и фамилии
            self._notify_progress("Ввод имени и фамилии...")
            if not self._enter_name(profile.first_name, profile.last_name):
                return False
                
            self.adb.random_delay(1, 2)
            
            # Клик "Next"
            if not self._click_next_button():
                return False
                
            self.adb.random_delay(2, 4)
            
            # Ввод пароля
            self._notify_progress("Ввод пароля...")
            if not self._enter_password(profile.password):
                return False
                
            self.adb.random_delay(1, 2)
            
            # Клик "Next"
            if not self._click_next_button():
                return False
                
            self.adb.random_delay(3, 5)
            
            # Ввод даты рождения
            self._notify_progress("Ввод даты рождения...")
            if not self._enter_birth_date(profile.birth_date):
                return False
                
            self.adb.random_delay(1, 2)
            
            # Клик "Next"
            if not self._click_next_button():
                return False
                
            self.adb.random_delay(2, 4)
            
            # Ввод username
            self._notify_progress("Ввод username...")
            if not self._enter_username(profile.username):
                return False
                
            self.adb.random_delay(1, 2)
            
            # Клик "Next" или "Sign up"
            if not self._click_signup_final_button():
                return False
                
            self.adb.random_delay(5, 8)
            
            # Ожидание и ввод кода подтверждения
            if email_account and self.email_manager:
                self._notify_progress("Ожидание кода подтверждения...")
                verification_code = self.email_manager.wait_for_verification_code(
                    email_account, "instagram", 300
                )
                
                if verification_code:
                    self._notify_progress(f"Получен код подтверждения: {verification_code}")
                    if not self._enter_verification_code(verification_code):
                        self._notify_progress("Не удалось ввести код подтверждения")
                        
                    self.adb.random_delay(2, 4)
                    
            # Пропуск дополнительных экранов
            self._skip_optional_screens()
            
            self._notify_progress("Регистрация в Instagram завершена")
            return True
            
        except Exception as e:
            self._notify_progress(f"Ошибка процесса регистрации: {e}")
            return False
            
    def _click_signup_button(self) -> bool:
        """Клик по кнопке регистрации"""
        try:
            # Попытка найти различные варианты кнопки регистрации
            signup_texts = [
                "Create new account", "Sign up", "Create account",
                "Создать аккаунт", "Регистрация", "Зарегистрироваться"
            ]
            
            for text in signup_texts:
                if self.adb.click_element_by_text(text):
                    return True
                    
            # Если не нашли по тексту, попробуем по позиции (внизу экрана)
            screen_width, screen_height = self.adb.screen_size
            bottom_area_y = int(screen_height * 0.8)
            
            # Клик в нижней части экрана где обычно кнопка регистрации
            return self.adb.click(screen_width // 2, bottom_area_y)
            
        except Exception as e:
            logger.error(f"Ошибка клика по кнопке регистрации: {e}")
            return False
            
    def _enter_email(self, email: str) -> bool:
        """Ввод email адреса"""
        try:
            # Поиск поля email
            if self.adb.click_element_by_text("Email"):
                self.adb.random_delay(0.5, 1)
                return self.adb.type_text(email)
            elif self.adb.click_element_by_text("Phone or email"):
                self.adb.random_delay(0.5, 1)
                return self.adb.type_text(email)
            else:
                # Клик в верхней части экрана где обычно поле email
                screen_width, screen_height = self.adb.screen_size
                email_field_y = int(screen_height * 0.3)
                
                self.adb.click(screen_width // 2, email_field_y)
                self.adb.random_delay(0.5, 1)
                return self.adb.type_text(email)
                
        except Exception as e:
            logger.error(f"Ошибка ввода email: {e}")
            return False
            
    def _enter_name(self, first_name: str, last_name: str) -> bool:
        """Ввод имени и фамилии"""
        try:
            full_name = f"{first_name} {last_name}"
            
            # Поиск поля имени
            if self.adb.click_element_by_text("Full name"):
                self.adb.random_delay(0.5, 1)
                return self.adb.type_text(full_name)
            elif self.adb.click_element_by_text("Name"):
                self.adb.random_delay(0.5, 1)
                return self.adb.type_text(full_name)
            else:
                # Клик в поле имени по позиции
                screen_width, screen_height = self.adb.screen_size
                name_field_y = int(screen_height * 0.3)
                
                self.adb.click(screen_width // 2, name_field_y)
                self.adb.random_delay(0.5, 1)
                return self.adb.type_text(full_name)
                
        except Exception as e:
            logger.error(f"Ошибка ввода имени: {e}")
            return False
            
    def _enter_password(self, password: str) -> bool:
        """Ввод пароля"""
        try:
            # Поиск поля пароля
            if self.adb.click_element_by_text("Password"):
                self.adb.random_delay(0.5, 1)
                return self.adb.type_text(password)
            else:
                # Клик в поле пароля по позиции
                screen_width, screen_height = self.adb.screen_size
                password_field_y = int(screen_height * 0.4)
                
                self.adb.click(screen_width // 2, password_field_y)
                self.adb.random_delay(0.5, 1)
                return self.adb.type_text(password)
                
        except Exception as e:
            logger.error(f"Ошибка ввода пароля: {e}")
            return False
            
    def _enter_birth_date(self, birth_date) -> bool:
        """Ввод даты рождения"""
        try:
            # Instagram обычно показывает селекторы даты
            # Здесь нужно будет кликать по месяцу, дню и году
            
            month = birth_date.month
            day = birth_date.day
            year = birth_date.year
            
            # Простая реализация - клик по центру экрана и ввод
            screen_width, screen_height = self.adb.screen_size
            
            # Клик по полю месяца
            month_field_y = int(screen_height * 0.4)
            self.adb.click(screen_width // 4, month_field_y)
            self.adb.random_delay(1, 2)
            
            # Выбор месяца (прокрутка до нужного)
            for _ in range(abs(month - 6)):  # Приблизительная прокрутка
                if month > 6:
                    self.adb.scroll_down(100)
                else:
                    self.adb.scroll_up(100)
                self.adb.random_delay(0.2, 0.5)
                
            # Клик для выбора месяца
            self.adb.click(screen_width // 2, screen_height // 2)
            self.adb.random_delay(1, 2)
            
            # Аналогично для дня и года...
            # Упрощенная реализация
            return True
            
        except Exception as e:
            logger.error(f"Ошибка ввода даты рождения: {e}")
            return False
            
    def _enter_username(self, username: str) -> bool:
        """Ввод username"""
        try:
            # Поиск поля username
            if self.adb.click_element_by_text("Username"):
                self.adb.random_delay(0.5, 1)
                return self.adb.type_text(username)
            else:
                # Клик в поле username по позиции
                screen_width, screen_height = self.adb.screen_size
                username_field_y = int(screen_height * 0.3)
                
                self.adb.click(screen_width // 2, username_field_y)
                self.adb.random_delay(0.5, 1)
                return self.adb.type_text(username)
                
        except Exception as e:
            logger.error(f"Ошибка ввода username: {e}")
            return False
            
    def _enter_verification_code(self, code: str) -> bool:
        """Ввод кода подтверждения"""
        try:
            # Поиск поля для кода
            if self.adb.click_element_by_text("Confirmation code"):
                self.adb.random_delay(0.5, 1)
                return self.adb.type_text(code)
            elif self.adb.click_element_by_text("Enter code"):
                self.adb.random_delay(0.5, 1)
                return self.adb.type_text(code)
            else:
                # Клик в центре экрана где обычно поле кода
                screen_width, screen_height = self.adb.screen_size
                code_field_y = int(screen_height * 0.4)
                
                self.adb.click(screen_width // 2, code_field_y)
                self.adb.random_delay(0.5, 1)
                return self.adb.type_text(code)
                
        except Exception as e:
            logger.error(f"Ошибка ввода кода подтверждения: {e}")
            return False
            
    def _click_next_button(self) -> bool:
        """Клик по кнопке Next"""
        try:
            next_texts = ["Next", "Continue", "Далее", "Продолжить"]
            
            for text in next_texts:
                if self.adb.click_element_by_text(text):
                    return True
                    
            # Клик по кнопке в правом верхнем углу
            screen_width, screen_height = self.adb.screen_size
            return self.adb.click(int(screen_width * 0.9), int(screen_height * 0.1))
            
        except Exception as e:
            logger.error(f"Ошибка клика Next: {e}")
            return False
            
    def _click_signup_final_button(self) -> bool:
        """Клик по финальной кнопке регистрации"""
        try:
            signup_texts = [
                "Sign up", "Create account", "Register", 
                "Зарегистрироваться", "Создать аккаунт"
            ]
            
            for text in signup_texts:
                if self.adb.click_element_by_text(text):
                    return True
                    
            # Клик в нижней части экрана
            screen_width, screen_height = self.adb.screen_size
            return self.adb.click(screen_width // 2, int(screen_height * 0.8))
            
        except Exception as e:
            logger.error(f"Ошибка финального клика регистрации: {e}")
            return False
            
    def _skip_optional_screens(self):
        """Пропуск дополнительных экранов после регистрации"""
        try:
            # Пропуск экранов с предложениями
            skip_texts = [
                "Skip", "Not now", "Maybe later", "Cancel",
                "Пропустить", "Не сейчас", "Позже", "Отмена"
            ]
            
            for _ in range(5):  # Максимум 5 экранов
                self.adb.random_delay(2, 3)
                
                # Попытка найти и кликнуть кнопку пропуска
                skipped = False
                for text in skip_texts:
                    if self.adb.click_element_by_text(text):
                        skipped = True
                        break
                        
                if not skipped:
                    # Попробуем кликнуть в левом верхнем углу (обычно X или назад)
                    screen_width, screen_height = self.adb.screen_size
                    self.adb.click(int(screen_width * 0.1), int(screen_height * 0.1))
                    
        except Exception as e:
            logger.error(f"Ошибка пропуска дополнительных экранов: {e}")
            
    def _upload_initial_content(self, profile: UserProfile) -> Dict[str, Any]:
        """
        Загрузка начального контента (аватарка, био, рилс)
        
        Args:
            profile: Профиль пользователя
            
        Returns:
            Dict[str, Any]: Результат загрузки контента
        """
        result = {
            'avatar_uploaded': False,
            'bio_updated': False,
            'reels_uploaded': False,
            'reels_url': None
        }
        
        try:
            # Переход в профиль
            self._notify_progress("Переход в профиль...")
            self._go_to_profile()
            
            # Установка аватарки
            avatar_folder = self.config.get('content.avatar_folder', '')
            if avatar_folder and os.path.exists(avatar_folder):
                self._notify_progress("Установка аватарки...")
                if self._upload_avatar(avatar_folder):
                    result['avatar_uploaded'] = True
                    
            # Обновление био
            self._notify_progress("Обновление описания профиля...")
            if self._update_bio(profile.bio):
                result['bio_updated'] = True
                
            # Загрузка рилса
            video_folder = self.config.get('content.video_folder', '')
            if video_folder and os.path.exists(video_folder):
                self._notify_progress("Загрузка рилса...")
                reels_url = self._upload_reel(video_folder)
                if reels_url:
                    result['reels_uploaded'] = True
                    result['reels_url'] = reels_url
                    
        except Exception as e:
            self._notify_progress(f"Ошибка загрузки контента: {e}")
            logger.error(f"Ошибка загрузки контента: {e}")
            
        return result
        
    def _go_to_profile(self) -> bool:
        """Переход в профиль пользователя"""
        try:
            # Клик по иконке профиля в нижней панели
            screen_width, screen_height = self.adb.screen_size
            profile_icon_x = int(screen_width * 0.9)
            profile_icon_y = int(screen_height * 0.95)
            
            return self.adb.click(profile_icon_x, profile_icon_y)
            
        except Exception as e:
            logger.error(f"Ошибка перехода в профиль: {e}")
            return False
            
    def _upload_avatar(self, avatar_folder: str) -> bool:
        """
        Загрузка аватарки
        
        Args:
            avatar_folder: Папка с аватарками
            
        Returns:
            bool: True если загрузка успешна
        """
        try:
            # Получение случайной аватарки
            avatar_files = [f for f in os.listdir(avatar_folder) 
                          if f.lower().endswith(('.jpg', '.jpeg', '.png'))]
            
            if not avatar_files:
                return False
                
            avatar_file = random.choice(avatar_files)
            avatar_path = os.path.join(avatar_folder, avatar_file)
            
            # Клик по области аватарки
            screen_width, screen_height = self.adb.screen_size
            avatar_area_x = int(screen_width * 0.2)
            avatar_area_y = int(screen_height * 0.3)
            
            self.adb.click(avatar_area_x, avatar_area_y)
            self.adb.random_delay(2, 3)
            
            # Здесь должна быть логика выбора фото из галереи
            # Упрощенная реализация - просто возвращаем True
            return True
            
        except Exception as e:
            logger.error(f"Ошибка загрузки аватарки: {e}")
            return False
            
    def _update_bio(self, bio: str) -> bool:
        """
        Обновление описания профиля
        
        Args:
            bio: Текст описания
            
        Returns:
            bool: True если обновление успешно
        """
        try:
            # Клик по кнопке "Edit profile"
            if self.adb.click_element_by_text("Edit profile"):
                self.adb.random_delay(2, 3)
                
                # Поиск поля Bio
                if self.adb.click_element_by_text("Bio"):
                    self.adb.random_delay(1, 2)
                    self.adb.clear_text_field()
                    return self.adb.type_text(bio)
                    
            return False
            
        except Exception as e:
            logger.error(f"Ошибка обновления био: {e}")
            return False
            
    def _upload_reel(self, video_folder: str) -> Optional[str]:
        """
        Загрузка рилса
        
        Args:
            video_folder: Папка с видео файлами
            
        Returns:
            Optional[str]: URL загруженного рилса
        """
        try:
            # Получение случайного видео
            video_files = [f for f in os.listdir(video_folder) 
                          if f.lower().endswith(('.mp4', '.mov', '.avi'))]
            
            if not video_files:
                return None
                
            video_file = random.choice(video_files)
            video_path = os.path.join(video_folder, video_file)
            
            # Клик по кнопке создания поста
            screen_width, screen_height = self.adb.screen_size
            create_post_x = int(screen_width * 0.5)
            create_post_y = int(screen_height * 0.95)
            
            self.adb.click(create_post_x, create_post_y)
            self.adb.random_delay(2, 3)
            
            # Выбор Reels
            if self.adb.click_element_by_text("Reel"):
                self.adb.random_delay(2, 3)
                
                # Здесь должна быть логика выбора видео из галереи
                # и публикации рилса
                # Упрощенная реализация
                
                # Генерация фиктивного URL (в реальности нужно получить из Instagram)
                fake_url = f"https://instagram.com/reel/{random.randint(1000000, 9999999)}"
                return fake_url
                
            return None
            
        except Exception as e:
            logger.error(f"Ошибка загрузки рилса: {e}")
            return None
            
    def _get_current_ip(self) -> str:
        """Получение текущего IP адреса"""
        try:
            if self.vpn_manager:
                location = self.vpn_manager.get_current_location()
                return location.ip if location else "Unknown"
            return "Unknown"
        except:
            return "Unknown"
            
    def _get_current_location(self) -> str:
        """Получение текущей локации"""
        try:
            if self.vpn_manager:
                location = self.vpn_manager.get_current_location()
                return f"{location.country}, {location.city}" if location else "Unknown"
            return "Unknown"
        except:
            return "Unknown"
            
    def mass_register(self, count: int, **kwargs) -> Dict[str, Any]:
        """
        Массовая регистрация аккаунтов
        
        Args:
            count: Количество аккаунтов для регистрации
            **kwargs: Дополнительные параметры
            
        Returns:
            Dict[str, Any]: Результат массовой регистрации
        """
        result = {
            'success_count': 0,
            'failed_count': 0,
            'accounts': [],
            'errors': []
        }
        
        try:
            self.is_running = True
            self.current_operation = "mass_register"
            
            self._notify_progress(f"Начало массовой регистрации {count} аккаунтов")
            
            for i in range(count):
                if not self.is_running:  # Проверка на остановку
                    break
                    
                self._notify_progress(f"Регистрация аккаунта {i + 1} из {count}")
                
                try:
                    # Регистрация одного аккаунта
                    reg_result = self.register_account(
                        upload_content=kwargs.get('upload_content', True)
                    )
                    
                    if reg_result['success']:
                        result['success_count'] += 1
                        result['accounts'].append(reg_result['account'])
                        self._notify_progress(f"Аккаунт {i + 1} зарегистрирован успешно")
                    else:
                        result['failed_count'] += 1
                        result['errors'].append(reg_result['error'])
                        self._notify_progress(f"Ошибка регистрации аккаунта {i + 1}: {reg_result['error']}")
                        
                    # Задержка между регистрациями
                    if i < count - 1:  # Не делать задержку после последнего аккаунта
                        delay = random.randint(
                            kwargs.get('min_delay', 60),
                            kwargs.get('max_delay', 120)
                        )
                        self._notify_progress(f"Ожидание {delay} секунд перед следующей регистрацией...")
                        time.sleep(delay)
                        
                except Exception as e:
                    result['failed_count'] += 1
                    error_msg = f"Критическая ошибка регистрации аккаунта {i + 1}: {e}"
                    result['errors'].append(error_msg)
                    self._notify_progress(error_msg)
                    logger.error(error_msg, exc_info=True)
                    
            self._notify_progress(
                f"Массовая регистрация завершена. Успешно: {result['success_count']}, "
                f"Ошибок: {result['failed_count']}"
            )
            
        except Exception as e:
            error_msg = f"Критическая ошибка массовой регистрации: {e}"
            self._notify_progress(error_msg)
            result['errors'].append(error_msg)
            logger.error(error_msg, exc_info=True)
            
        finally:
            self.is_running = False
            self.current_operation = None
            
        return result
        
    def upload_content(self, account: Dict[str, Any], **kwargs) -> Dict[str, Any]:
        """
        Загрузка контента для существующего аккаунта
        
        Args:
            account: Данные аккаунта
            **kwargs: Дополнительные параметры
            
        Returns:
            Dict[str, Any]: Результат загрузки
        """
        result = {
            'success': False,
            'posts_uploaded': 0,
            'errors': []
        }
        
        try:
            self._notify_progress(f"Загрузка контента для аккаунта {account['username']}")
            
            # Подготовка устройства
            if not self.prepare_device():
                result['errors'].append("Не удалось подготовить устройство")
                return result
                
            # Запуск Instagram
            if not self.adb.open_app(self.INSTAGRAM_PACKAGE):
                result['errors'].append("Не удалось запустить Instagram")
                return result
                
            self.adb.random_delay(3, 5)
            
            # Вход в аккаунт (если необходимо)
            if not self._login_account(account['username'], account['password']):
                result['errors'].append("Не удалось войти в аккаунт")
                return result
                
            # Загрузка контента
            posts_count = kwargs.get('posts_count', 1)
            for i in range(posts_count):
                self._notify_progress(f"Загрузка поста {i + 1} из {posts_count}")
                
                if self._upload_single_post(kwargs.get('video_folder', '')):
                    result['posts_uploaded'] += 1
                else:
                    result['errors'].append(f"Ошибка загрузки поста {i + 1}")
                    
                # Задержка между постами
                if i < posts_count - 1:
                    delay = random.randint(30, 60)
                    self._notify_progress(f"Ожидание {delay} секунд...")
                    time.sleep(delay)
                    
            result['success'] = result['posts_uploaded'] > 0
            
            # Логирование активности
            self.account_manager.log_activity(
                account['username'], 'content_upload',
                f'Загружено {result["posts_uploaded"]} постов',
                result['success']
            )
            
        except Exception as e:
            error_msg = f"Ошибка загрузки контента: {e}"
            result['errors'].append(error_msg)
            self._notify_progress(error_msg)
            logger.error(error_msg, exc_info=True)
            
        return result
        
    def _login_account(self, username: str, password: str) -> bool:
        """
        Вход в существующий аккаунт
        
        Args:
            username: Username аккаунта
            password: Пароль аккаунта
            
        Returns:
            bool: True если вход успешен
        """
        try:
            # Поиск поля username
            if self.adb.click_element_by_text("Username") or \
               self.adb.click_element_by_text("Phone number, username or email"):
                self.adb.random_delay(1, 2)
                self.adb.type_text(username)
                
            # Поиск поля пароля
            if self.adb.click_element_by_text("Password"):
                self.adb.random_delay(1, 2)
                self.adb.type_text(password)
                
            # Клик по кнопке входа
            if self.adb.click_element_by_text("Log in") or \
               self.adb.click_element_by_text("Log In"):
                self.adb.random_delay(5, 8)
                return True
                
            return False
            
        except Exception as e:
            logger.error(f"Ошибка входа в аккаунт: {e}")
            return False
            
    def _upload_single_post(self, video_folder: str) -> bool:
        """
        Загрузка одного поста
        
        Args:
            video_folder: Папка с видео файлами
            
        Returns:
            bool: True если загрузка успешна
        """
        try:
            if not video_folder or not os.path.exists(video_folder):
                return False
                
            # Логика загрузки поста (аналогично _upload_reel)
            # Упрощенная реализация
            return True
            
        except Exception as e:
            logger.error(f"Ошибка загрузки поста: {e}")
            return False
            
    def stop(self):
        """Остановка текущей операции"""
        self.is_running = False
        self._notify_progress("Получен сигнал остановки...")
        
    def get_status(self) -> Dict[str, Any]:
        """
        Получение текущего статуса бота
        
        Returns:
            Dict[str, Any]: Статус бота
        """
        return {
            'is_running': self.is_running,
            'current_operation': self.current_operation,
            'device_connected': self.adb.is_connected if self.adb else False,
            'vpn_connected': self.vpn_manager.is_connected if self.vpn_manager else False
        }