#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Configuration Manager для управления настройками приложения
Сохранение и загрузка конфигурации в JSON формате
"""

import json
import os
import logging
from typing import Dict, Any, Optional, List
from pathlib import Path

logger = logging.getLogger(__name__)

class ConfigManager:
    """Менеджер конфигурации приложения"""
    
    def __init__(self, config_file: str = "config.json"):
        """
        Инициализация менеджера конфигурации
        
        Args:
            config_file: Путь к файлу конфигурации
        """
        self.config_file = config_file
        self.config_path = Path(config_file)
        self.config = self._load_default_config()
        
        # Создание директории если не существует
        self.config_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Загрузка существующей конфигурации
        self.load_config()
        
    def _load_default_config(self) -> Dict[str, Any]:
        """
        Загрузка конфигурации по умолчанию
        
        Returns:
            Dict[str, Any]: Конфигурация по умолчанию
        """
        return {
            # Настройки устройства
            "device": {
                "device_id": "",
                "screen_width": 1080,
                "screen_height": 1920
            },
            
            # Настройки VPN
            "vpn": {
                "provider": "nordvpn",
                "config_path": "",
                "auto_change_location": True,
                "exclude_countries": [],
                "change_interval_minutes": 30
            },
            
            # Настройки Email API
            "email": {
                "provider": "temp-mail",
                "api_key": "",
                "custom_api_url": "",
                "verification_timeout": 300
            },
            
            # Настройки регистрации
            "registration": {
                "min_delay": 2,
                "max_delay": 5,
                "click_duration_min": 150,
                "click_duration_max": 300,
                "use_vpn": True,
                "clear_data": True,
                "upload_after_registration": True,
                "retry_attempts": 3
            },
            
            # Настройки контента
            "content": {
                "video_folder": "",
                "avatar_folder": "",
                "video_formats": [".mp4", ".mov", ".avi"],
                "avatar_formats": [".jpg", ".jpeg", ".png"],
                "max_video_size_mb": 100,
                "max_avatar_size_mb": 5
            },
            
            # Настройки генерации данных
            "data_generation": {
                "locale": "en_US",
                "password_complexity": "medium",
                "password_length": 12,
                "bio_style": "random",
                "min_age": 18,
                "max_age": 35
            },
            
            # Настройки прокси (если используется)
            "proxy": {
                "enabled": False,
                "type": "http",  # http, socks4, socks5
                "host": "",
                "port": 0,
                "username": "",
                "password": ""
            },
            
            # Настройки логирования
            "logging": {
                "level": "INFO",
                "log_file": "instagram_bot.log",
                "max_log_size_mb": 10,
                "backup_count": 5
            },
            
            # Настройки UI
            "ui": {
                "theme": "light",
                "language": "ru",
                "window_width": 1200,
                "window_height": 800,
                "auto_save_accounts": True
            },
            
            # Настройки Instagram
            "instagram": {
                "package_name": "com.instagram.android",
                "wait_timeout": 10,
                "max_login_attempts": 3,
                "post_upload_delay": 30
            }
        }
        
    def load_config(self) -> bool:
        """
        Загрузка конфигурации из файла
        
        Returns:
            bool: True если загрузка успешна
        """
        try:
            if self.config_path.exists():
                with open(self.config_path, 'r', encoding='utf-8') as f:
                    loaded_config = json.load(f)
                    
                # Обновление конфигурации с сохранением структуры по умолчанию
                self._merge_config(self.config, loaded_config)
                
                logger.info(f"Конфигурация загружена из {self.config_file}")
                return True
            else:
                logger.info("Файл конфигурации не найден, используется конфигурация по умолчанию")
                self.save_config()  # Сохраняем конфигурацию по умолчанию
                return True
                
        except Exception as e:
            logger.error(f"Ошибка загрузки конфигурации: {e}")
            return False
            
    def save_config(self) -> bool:
        """
        Сохранение конфигурации в файл
        
        Returns:
            bool: True если сохранение успешно
        """
        try:
            with open(self.config_path, 'w', encoding='utf-8') as f:
                json.dump(self.config, f, ensure_ascii=False, indent=2)
                
            logger.info(f"Конфигурация сохранена в {self.config_file}")
            return True
            
        except Exception as e:
            logger.error(f"Ошибка сохранения конфигурации: {e}")
            return False
            
    def _merge_config(self, default: Dict[str, Any], loaded: Dict[str, Any]):
        """
        Слияние загруженной конфигурации с конфигурацией по умолчанию
        
        Args:
            default: Конфигурация по умолчанию
            loaded: Загруженная конфигурация
        """
        for key, value in loaded.items():
            if key in default:
                if isinstance(value, dict) and isinstance(default[key], dict):
                    self._merge_config(default[key], value)
                else:
                    default[key] = value
            else:
                default[key] = value
                
    def get(self, key_path: str, default_value: Any = None) -> Any:
        """
        Получение значения конфигурации по пути
        
        Args:
            key_path: Путь к ключу (например, "device.device_id")
            default_value: Значение по умолчанию
            
        Returns:
            Any: Значение конфигурации
        """
        try:
            keys = key_path.split('.')
            value = self.config
            
            for key in keys:
                if isinstance(value, dict) and key in value:
                    value = value[key]
                else:
                    return default_value
                    
            return value
            
        except Exception as e:
            logger.error(f"Ошибка получения конфигурации {key_path}: {e}")
            return default_value
            
    def set(self, key_path: str, value: Any) -> bool:
        """
        Установка значения конфигурации по пути
        
        Args:
            key_path: Путь к ключу (например, "device.device_id")
            value: Новое значение
            
        Returns:
            bool: True если установка успешна
        """
        try:
            keys = key_path.split('.')
            config_ref = self.config
            
            # Навигация до предпоследнего ключа
            for key in keys[:-1]:
                if key not in config_ref:
                    config_ref[key] = {}
                config_ref = config_ref[key]
                
            # Установка значения
            config_ref[keys[-1]] = value
            
            logger.debug(f"Установлено {key_path} = {value}")
            return True
            
        except Exception as e:
            logger.error(f"Ошибка установки конфигурации {key_path}: {e}")
            return False
            
    def get_section(self, section: str) -> Dict[str, Any]:
        """
        Получение целой секции конфигурации
        
        Args:
            section: Имя секции
            
        Returns:
            Dict[str, Any]: Секция конфигурации
        """
        return self.config.get(section, {})
        
    def set_section(self, section: str, values: Dict[str, Any]) -> bool:
        """
        Установка целой секции конфигурации
        
        Args:
            section: Имя секции
            values: Значения секции
            
        Returns:
            bool: True если установка успешна
        """
        try:
            self.config[section] = values
            logger.debug(f"Установлена секция {section}")
            return True
            
        except Exception as e:
            logger.error(f"Ошибка установки секции {section}: {e}")
            return False
            
    def save_settings(self, settings: Dict[str, Any]) -> bool:
        """
        Сохранение настроек из UI
        
        Args:
            settings: Словарь с настройками
            
        Returns:
            bool: True если сохранение успешно
        """
        try:
            # Маппинг настроек UI на конфигурацию
            mapping = {
                'device_id': 'device.device_id',
                'vpn_provider': 'vpn.provider',
                'vpn_config_path': 'vpn.config_path',
                'email_api_url': 'email.custom_api_url',
                'email_api_key': 'email.api_key',
                'video_folder': 'content.video_folder',
                'avatar_folder': 'content.avatar_folder'
            }
            
            # Применение настроек
            for ui_key, config_path in mapping.items():
                if ui_key in settings:
                    self.set(config_path, settings[ui_key])
                    
            # Сохранение в файл
            return self.save_config()
            
        except Exception as e:
            logger.error(f"Ошибка сохранения настроек: {e}")
            return False
            
    def load_settings(self) -> Dict[str, Any]:
        """
        Загрузка настроек для UI
        
        Returns:
            Dict[str, Any]: Словарь с настройками для UI
        """
        try:
            return {
                'device_id': self.get('device.device_id', ''),
                'vpn_provider': self.get('vpn.provider', 'nordvpn'),
                'vpn_config_path': self.get('vpn.config_path', ''),
                'email_api_url': self.get('email.custom_api_url', ''),
                'email_api_key': self.get('email.api_key', ''),
                'video_folder': self.get('content.video_folder', ''),
                'avatar_folder': self.get('content.avatar_folder', '')
            }
            
        except Exception as e:
            logger.error(f"Ошибка загрузки настроек: {e}")
            return {}
            
    def validate_config(self) -> List[str]:
        """
        Валидация конфигурации
        
        Returns:
            List[str]: Список ошибок валидации
        """
        errors = []
        
        try:
            # Проверка папок
            video_folder = self.get('content.video_folder')
            if video_folder and not os.path.exists(video_folder):
                errors.append(f"Папка с видео не существует: {video_folder}")
                
            avatar_folder = self.get('content.avatar_folder')
            if avatar_folder and not os.path.exists(avatar_folder):
                errors.append(f"Папка с аватарками не существует: {avatar_folder}")
                
            # Проверка VPN конфигурации
            vpn_config = self.get('vpn.config_path')
            if vpn_config and not os.path.exists(vpn_config):
                errors.append(f"VPN конфигурация не найдена: {vpn_config}")
                
            # Проверка диапазонов значений
            min_delay = self.get('registration.min_delay', 0)
            max_delay = self.get('registration.max_delay', 0)
            if min_delay >= max_delay:
                errors.append("Минимальная задержка должна быть меньше максимальной")
                
            # Проверка возрастных ограничений
            min_age = self.get('data_generation.min_age', 0)
            max_age = self.get('data_generation.max_age', 0)
            if min_age >= max_age or min_age < 13:
                errors.append("Некорректные возрастные ограничения")
                
        except Exception as e:
            errors.append(f"Ошибка валидации конфигурации: {e}")
            
        return errors
        
    def reset_to_defaults(self) -> bool:
        """
        Сброс конфигурации к значениям по умолчанию
        
        Returns:
            bool: True если сброс успешен
        """
        try:
            self.config = self._load_default_config()
            return self.save_config()
            
        except Exception as e:
            logger.error(f"Ошибка сброса конфигурации: {e}")
            return False
            
    def backup_config(self, backup_path: Optional[str] = None) -> bool:
        """
        Создание резервной копии конфигурации
        
        Args:
            backup_path: Путь для резервной копии
            
        Returns:
            bool: True если резервное копирование успешно
        """
        try:
            if not backup_path:
                backup_path = f"{self.config_file}.backup"
                
            with open(backup_path, 'w', encoding='utf-8') as f:
                json.dump(self.config, f, ensure_ascii=False, indent=2)
                
            logger.info(f"Резервная копия конфигурации создана: {backup_path}")
            return True
            
        except Exception as e:
            logger.error(f"Ошибка создания резервной копии: {e}")
            return False
            
    def restore_config(self, backup_path: str) -> bool:
        """
        Восстановление конфигурации из резервной копии
        
        Args:
            backup_path: Путь к резервной копии
            
        Returns:
            bool: True если восстановление успешно
        """
        try:
            if not os.path.exists(backup_path):
                logger.error(f"Резервная копия не найдена: {backup_path}")
                return False
                
            with open(backup_path, 'r', encoding='utf-8') as f:
                self.config = json.load(f)
                
            # Сохранение восстановленной конфигурации
            self.save_config()
            
            logger.info(f"Конфигурация восстановлена из: {backup_path}")
            return True
            
        except Exception as e:
            logger.error(f"Ошибка восстановления конфигурации: {e}")
            return False
            
    def get_config_info(self) -> Dict[str, Any]:
        """
        Получение информации о конфигурации
        
        Returns:
            Dict[str, Any]: Информация о конфигурации
        """
        try:
            config_stat = os.stat(self.config_path) if self.config_path.exists() else None
            
            return {
                'config_file': str(self.config_path),
                'exists': self.config_path.exists(),
                'size_bytes': config_stat.st_size if config_stat else 0,
                'modified_time': config_stat.st_mtime if config_stat else 0,
                'sections_count': len(self.config),
                'validation_errors': self.validate_config()
            }
            
        except Exception as e:
            logger.error(f"Ошибка получения информации о конфигурации: {e}")
            return {}