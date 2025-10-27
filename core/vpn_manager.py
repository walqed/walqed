#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
VPN Manager для смены IP адреса и геолокации
Поддерживает различные VPN провайдеры и автоматическую смену серверов
"""

import subprocess
import time
import random
import logging
import json
import requests
from typing import Dict, List, Optional, Tuple
import os
from dataclasses import dataclass
from enum import Enum

logger = logging.getLogger(__name__)

class VPNProvider(Enum):
    """Поддерживаемые VPN провайдеры"""
    NORDVPN = "nordvpn"
    EXPRESSVPN = "expressvpn"
    SURFSHARK = "surfshark"
    CUSTOM = "custom"

@dataclass
class VPNServer:
    """Информация о VPN сервере"""
    name: str
    country: str
    city: str
    load: int = 0
    ping: int = 0
    
@dataclass
class LocationInfo:
    """Информация о текущей геолокации"""
    ip: str
    country: str
    city: str
    region: str
    timezone: str
    isp: str

class VPNManager:
    """Менеджер VPN соединений"""
    
    def __init__(self, provider: VPNProvider = VPNProvider.NORDVPN, 
                 config_path: Optional[str] = None):
        """
        Инициализация VPN менеджера
        
        Args:
            provider: VPN провайдер
            config_path: Путь к конфигурационному файлу
        """
        self.provider = provider
        self.config_path = config_path
        self.current_server = None
        self.is_connected = False
        self.available_servers = []
        self.used_servers = set()
        
        # Загрузка списка серверов
        self._load_servers()
        
    def _load_servers(self):
        """Загрузка списка доступных серверов"""
        try:
            if self.provider == VPNProvider.NORDVPN:
                self._load_nordvpn_servers()
            elif self.provider == VPNProvider.EXPRESSVPN:
                self._load_expressvpn_servers()
            elif self.provider == VPNProvider.SURFSHARK:
                self._load_surfshark_servers()
            elif self.provider == VPNProvider.CUSTOM:
                self._load_custom_servers()
                
            logger.info(f"Загружено {len(self.available_servers)} серверов")
            
        except Exception as e:
            logger.error(f"Ошибка загрузки серверов: {e}")
            
    def _load_nordvpn_servers(self):
        """Загрузка серверов NordVPN"""
        try:
            # Получение списка серверов через API NordVPN
            response = requests.get("https://api.nordvpn.com/v1/servers", timeout=10)
            if response.status_code == 200:
                servers_data = response.json()
                
                for server in servers_data:
                    if server.get('status') == 'online':
                        country = server.get('locations', [{}])[0].get('country', {}).get('name', 'Unknown')
                        city = server.get('locations', [{}])[0].get('country', {}).get('city', {}).get('name', 'Unknown')
                        
                        vpn_server = VPNServer(
                            name=server.get('hostname', ''),
                            country=country,
                            city=city,
                            load=server.get('load', 0)
                        )
                        self.available_servers.append(vpn_server)
                        
        except Exception as e:
            logger.error(f"Ошибка загрузки серверов NordVPN: {e}")
            # Добавление базовых серверов как fallback
            self._add_fallback_servers()
            
    def _load_expressvpn_servers(self):
        """Загрузка серверов ExpressVPN"""
        # ExpressVPN не предоставляет публичный API, используем предустановленный список
        servers = [
            VPNServer("usa-california-1", "USA", "Los Angeles"),
            VPNServer("usa-newyork-1", "USA", "New York"),
            VPNServer("uk-london-1", "UK", "London"),
            VPNServer("germany-frankfurt-1", "Germany", "Frankfurt"),
            VPNServer("france-paris-1", "France", "Paris"),
            VPNServer("netherlands-amsterdam-1", "Netherlands", "Amsterdam"),
            VPNServer("canada-toronto-1", "Canada", "Toronto"),
            VPNServer("australia-sydney-1", "Australia", "Sydney"),
            VPNServer("japan-tokyo-1", "Japan", "Tokyo"),
            VPNServer("singapore-1", "Singapore", "Singapore"),
        ]
        self.available_servers.extend(servers)
        
    def _load_surfshark_servers(self):
        """Загрузка серверов Surfshark"""
        servers = [
            VPNServer("us-nyc", "USA", "New York"),
            VPNServer("us-lax", "USA", "Los Angeles"),
            VPNServer("uk-lon", "UK", "London"),
            VPNServer("de-fra", "Germany", "Frankfurt"),
            VPNServer("fr-par", "France", "Paris"),
            VPNServer("nl-ams", "Netherlands", "Amsterdam"),
            VPNServer("ca-tor", "Canada", "Toronto"),
            VPNServer("au-syd", "Australia", "Sydney"),
            VPNServer("jp-tok", "Japan", "Tokyo"),
            VPNServer("sg-sng", "Singapore", "Singapore"),
        ]
        self.available_servers.extend(servers)
        
    def _load_custom_servers(self):
        """Загрузка пользовательских серверов из конфига"""
        if not self.config_path or not os.path.exists(self.config_path):
            logger.warning("Конфигурационный файл не найден")
            return
            
        try:
            with open(self.config_path, 'r', encoding='utf-8') as f:
                config = json.load(f)
                
            servers_data = config.get('servers', [])
            for server_data in servers_data:
                server = VPNServer(
                    name=server_data.get('name', ''),
                    country=server_data.get('country', ''),
                    city=server_data.get('city', ''),
                    load=server_data.get('load', 0)
                )
                self.available_servers.append(server)
                
        except Exception as e:
            logger.error(f"Ошибка загрузки пользовательских серверов: {e}")
            
    def _add_fallback_servers(self):
        """Добавление базовых серверов как fallback"""
        fallback_servers = [
            VPNServer("us-1", "USA", "New York"),
            VPNServer("us-2", "USA", "Los Angeles"),
            VPNServer("uk-1", "UK", "London"),
            VPNServer("de-1", "Germany", "Berlin"),
            VPNServer("fr-1", "France", "Paris"),
            VPNServer("nl-1", "Netherlands", "Amsterdam"),
            VPNServer("ca-1", "Canada", "Toronto"),
            VPNServer("au-1", "Australia", "Sydney"),
            VPNServer("jp-1", "Japan", "Tokyo"),
            VPNServer("sg-1", "Singapore", "Singapore"),
        ]
        self.available_servers.extend(fallback_servers)
        
    def get_current_location(self) -> Optional[LocationInfo]:
        """
        Получение информации о текущей геолокации
        
        Returns:
            Optional[LocationInfo]: Информация о локации
        """
        try:
            # Используем несколько сервисов для получения информации об IP
            services = [
                "http://ipinfo.io/json",
                "https://ipapi.co/json/",
                "http://ip-api.com/json/"
            ]
            
            for service_url in services:
                try:
                    response = requests.get(service_url, timeout=5)
                    if response.status_code == 200:
                        data = response.json()
                        
                        # Обработка разных форматов ответов
                        if 'ipinfo.io' in service_url:
                            return LocationInfo(
                                ip=data.get('ip', ''),
                                country=data.get('country', ''),
                                city=data.get('city', ''),
                                region=data.get('region', ''),
                                timezone=data.get('timezone', ''),
                                isp=data.get('org', '')
                            )
                        elif 'ipapi.co' in service_url:
                            return LocationInfo(
                                ip=data.get('ip', ''),
                                country=data.get('country_name', ''),
                                city=data.get('city', ''),
                                region=data.get('region', ''),
                                timezone=data.get('timezone', ''),
                                isp=data.get('org', '')
                            )
                        elif 'ip-api.com' in service_url:
                            return LocationInfo(
                                ip=data.get('query', ''),
                                country=data.get('country', ''),
                                city=data.get('city', ''),
                                region=data.get('regionName', ''),
                                timezone=data.get('timezone', ''),
                                isp=data.get('isp', '')
                            )
                            
                except Exception as e:
                    logger.debug(f"Ошибка получения данных от {service_url}: {e}")
                    continue
                    
            logger.error("Не удалось получить информацию о геолокации")
            return None
            
        except Exception as e:
            logger.error(f"Ошибка получения геолокации: {e}")
            return None
            
    def connect_to_random_server(self, exclude_countries: List[str] = None) -> bool:
        """
        Подключение к случайному серверу
        
        Args:
            exclude_countries: Список стран для исключения
            
        Returns:
            bool: True если подключение успешно
        """
        try:
            exclude_countries = exclude_countries or []
            
            # Фильтрация доступных серверов
            available = [
                server for server in self.available_servers 
                if (server.country not in exclude_countries and 
                    server.name not in self.used_servers)
            ]
            
            if not available:
                logger.warning("Нет доступных серверов, сброс использованных")
                self.used_servers.clear()
                available = [
                    server for server in self.available_servers 
                    if server.country not in exclude_countries
                ]
                
            if not available:
                logger.error("Нет серверов для подключения")
                return False
                
            # Выбор случайного сервера
            server = random.choice(available)
            
            return self.connect_to_server(server)
            
        except Exception as e:
            logger.error(f"Ошибка подключения к случайному серверу: {e}")
            return False
            
    def connect_to_server(self, server: VPNServer) -> bool:
        """
        Подключение к конкретному серверу
        
        Args:
            server: Сервер для подключения
            
        Returns:
            bool: True если подключение успешно
        """
        try:
            logger.info(f"Подключение к серверу: {server.name} ({server.country}, {server.city})")
            
            # Отключение от текущего сервера
            if self.is_connected:
                self.disconnect()
                
            # Подключение в зависимости от провайдера
            success = False
            if self.provider == VPNProvider.NORDVPN:
                success = self._connect_nordvpn(server)
            elif self.provider == VPNProvider.EXPRESSVPN:
                success = self._connect_expressvpn(server)
            elif self.provider == VPNProvider.SURFSHARK:
                success = self._connect_surfshark(server)
            elif self.provider == VPNProvider.CUSTOM:
                success = self._connect_custom(server)
                
            if success:
                self.current_server = server
                self.is_connected = True
                self.used_servers.add(server.name)
                
                # Ожидание установки соединения
                time.sleep(5)
                
                # Проверка смены IP
                new_location = self.get_current_location()
                if new_location:
                    logger.info(f"Новый IP: {new_location.ip} ({new_location.country}, {new_location.city})")
                    return True
                else:
                    logger.warning("Не удалось проверить смену IP")
                    return True  # Возвращаем True, так как команда подключения прошла успешно
            else:
                logger.error(f"Не удалось подключиться к серверу {server.name}")
                return False
                
        except Exception as e:
            logger.error(f"Ошибка подключения к серверу: {e}")
            return False
            
    def _connect_nordvpn(self, server: VPNServer) -> bool:
        """Подключение к NordVPN серверу"""
        try:
            # Команда подключения к NordVPN
            cmd = f"nordvpn connect {server.name}"
            result = subprocess.run(cmd.split(), capture_output=True, text=True, timeout=30)
            
            if result.returncode == 0:
                logger.info(f"NordVPN подключен к {server.name}")
                return True
            else:
                logger.error(f"Ошибка NordVPN: {result.stderr}")
                return False
                
        except subprocess.TimeoutExpired:
            logger.error("Таймаут подключения NordVPN")
            return False
        except Exception as e:
            logger.error(f"Ошибка подключения NordVPN: {e}")
            return False
            
    def _connect_expressvpn(self, server: VPNServer) -> bool:
        """Подключение к ExpressVPN серверу"""
        try:
            # Команда подключения к ExpressVPN
            cmd = f"expressvpn connect {server.name}"
            result = subprocess.run(cmd.split(), capture_output=True, text=True, timeout=30)
            
            if result.returncode == 0:
                logger.info(f"ExpressVPN подключен к {server.name}")
                return True
            else:
                logger.error(f"Ошибка ExpressVPN: {result.stderr}")
                return False
                
        except subprocess.TimeoutExpired:
            logger.error("Таймаут подключения ExpressVPN")
            return False
        except Exception as e:
            logger.error(f"Ошибка подключения ExpressVPN: {e}")
            return False
            
    def _connect_surfshark(self, server: VPNServer) -> bool:
        """Подключение к Surfshark серверу"""
        try:
            # Команда подключения к Surfshark
            cmd = f"surfshark-vpn attack {server.name}"
            result = subprocess.run(cmd.split(), capture_output=True, text=True, timeout=30)
            
            if result.returncode == 0:
                logger.info(f"Surfshark подключен к {server.name}")
                return True
            else:
                logger.error(f"Ошибка Surfshark: {result.stderr}")
                return False
                
        except subprocess.TimeoutExpired:
            logger.error("Таймаут подключения Surfshark")
            return False
        except Exception as e:
            logger.error(f"Ошибка подключения Surfshark: {e}")
            return False
            
    def _connect_custom(self, server: VPNServer) -> bool:
        """Подключение к пользовательскому VPN серверу"""
        try:
            if not self.config_path:
                logger.error("Не указан путь к конфигурации")
                return False
                
            # Для пользовательских VPN предполагаем использование OpenVPN
            config_file = f"{self.config_path}/{server.name}.ovpn"
            
            if not os.path.exists(config_file):
                logger.error(f"Конфигурационный файл не найден: {config_file}")
                return False
                
            # Команда подключения OpenVPN
            cmd = f"openvpn --config {config_file} --daemon"
            result = subprocess.run(cmd.split(), capture_output=True, text=True)
            
            if result.returncode == 0:
                logger.info(f"OpenVPN подключен к {server.name}")
                return True
            else:
                logger.error(f"Ошибка OpenVPN: {result.stderr}")
                return False
                
        except Exception as e:
            logger.error(f"Ошибка подключения пользовательского VPN: {e}")
            return False
            
    def disconnect(self) -> bool:
        """
        Отключение от VPN
        
        Returns:
            bool: True если отключение успешно
        """
        try:
            logger.info("Отключение от VPN")
            
            success = False
            if self.provider == VPNProvider.NORDVPN:
                success = self._disconnect_nordvpn()
            elif self.provider == VPNProvider.EXPRESSVPN:
                success = self._disconnect_expressvpn()
            elif self.provider == VPNProvider.SURFSHARK:
                success = self._disconnect_surfshark()
            elif self.provider == VPNProvider.CUSTOM:
                success = self._disconnect_custom()
                
            if success:
                self.current_server = None
                self.is_connected = False
                time.sleep(2)  # Ждем полного отключения
                
            return success
            
        except Exception as e:
            logger.error(f"Ошибка отключения VPN: {e}")
            return False
            
    def _disconnect_nordvpn(self) -> bool:
        """Отключение от NordVPN"""
        try:
            result = subprocess.run(["nordvpn", "disconnect"], 
                                  capture_output=True, text=True, timeout=15)
            return result.returncode == 0
        except Exception as e:
            logger.error(f"Ошибка отключения NordVPN: {e}")
            return False
            
    def _disconnect_expressvpn(self) -> bool:
        """Отключение от ExpressVPN"""
        try:
            result = subprocess.run(["expressvpn", "disconnect"], 
                                  capture_output=True, text=True, timeout=15)
            return result.returncode == 0
        except Exception as e:
            logger.error(f"Ошибка отключения ExpressVPN: {e}")
            return False
            
    def _disconnect_surfshark(self) -> bool:
        """Отключение от Surfshark"""
        try:
            result = subprocess.run(["surfshark-vpn", "down"], 
                                  capture_output=True, text=True, timeout=15)
            return result.returncode == 0
        except Exception as e:
            logger.error(f"Ошибка отключения Surfshark: {e}")
            return False
            
    def _disconnect_custom(self) -> bool:
        """Отключение от пользовательского VPN"""
        try:
            # Завершение процессов OpenVPN
            subprocess.run(["pkill", "openvpn"], capture_output=True)
            return True
        except Exception as e:
            logger.error(f"Ошибка отключения пользовательского VPN: {e}")
            return False
            
    def change_location(self, exclude_countries: List[str] = None, 
                       max_attempts: int = 3) -> bool:
        """
        Смена геолокации с проверкой
        
        Args:
            exclude_countries: Страны для исключения
            max_attempts: Максимальное количество попыток
            
        Returns:
            bool: True если смена прошла успешно
        """
        try:
            # Получение текущей локации
            current_location = self.get_current_location()
            current_ip = current_location.ip if current_location else None
            
            for attempt in range(max_attempts):
                logger.info(f"Попытка смены локации {attempt + 1}/{max_attempts}")
                
                if self.connect_to_random_server(exclude_countries):
                    # Проверка смены IP
                    time.sleep(3)
                    new_location = self.get_current_location()
                    
                    if new_location and new_location.ip != current_ip:
                        logger.info(f"Локация изменена: {current_ip} -> {new_location.ip}")
                        logger.info(f"Новая локация: {new_location.country}, {new_location.city}")
                        return True
                    else:
                        logger.warning("IP адрес не изменился, повторная попытка")
                        self.disconnect()
                        time.sleep(2)
                else:
                    logger.warning(f"Не удалось подключиться, попытка {attempt + 1}")
                    time.sleep(2)
                    
            logger.error("Не удалось изменить локацию после всех попыток")
            return False
            
        except Exception as e:
            logger.error(f"Ошибка смены локации: {e}")
            return False
            
    def get_server_by_country(self, country: str) -> Optional[VPNServer]:
        """
        Получение сервера по стране
        
        Args:
            country: Название страны
            
        Returns:
            Optional[VPNServer]: Сервер в указанной стране
        """
        servers = [s for s in self.available_servers 
                  if s.country.lower() == country.lower()]
        
        if servers:
            return random.choice(servers)
        else:
            return None
            
    def connect_to_country(self, country: str) -> bool:
        """
        Подключение к серверу в указанной стране
        
        Args:
            country: Название страны
            
        Returns:
            bool: True если подключение успешно
        """
        server = self.get_server_by_country(country)
        if server:
            return self.connect_to_server(server)
        else:
            logger.error(f"Сервер в стране {country} не найден")
            return False
            
    def get_connection_status(self) -> Dict:
        """
        Получение статуса VPN соединения
        
        Returns:
            Dict: Информация о соединении
        """
        status = {
            'is_connected': self.is_connected,
            'current_server': None,
            'current_location': None
        }
        
        if self.current_server:
            status['current_server'] = {
                'name': self.current_server.name,
                'country': self.current_server.country,
                'city': self.current_server.city
            }
            
        location = self.get_current_location()
        if location:
            status['current_location'] = {
                'ip': location.ip,
                'country': location.country,
                'city': location.city,
                'isp': location.isp
            }
            
        return status
        
    def reset_used_servers(self):
        """Сброс списка использованных серверов"""
        self.used_servers.clear()
        logger.info("Список использованных серверов сброшен")
        
    def get_available_countries(self) -> List[str]:
        """
        Получение списка доступных стран
        
        Returns:
            List[str]: Список стран
        """
        countries = list(set(server.country for server in self.available_servers))
        return sorted(countries)