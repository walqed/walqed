#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ADB Controller для управления Android устройством
Реализует подключение, клики, свайпы, ввод текста и другие операции
"""

import subprocess
import time
import random
import logging
import re
import cv2
import numpy as np
from typing import Tuple, List, Optional, Dict
import uiautomator2 as u2
from PIL import Image
import io
import os

logger = logging.getLogger(__name__)

class ADBController:
    """Контроллер для управления Android устройством через ADB"""
    
    def __init__(self, device_id: Optional[str] = None):
        """
        Инициализация контроллера ADB
        
        Args:
            device_id: ID устройства (если None, используется первое доступное)
        """
        self.device_id = device_id
        self.device = None
        self.screen_size = None
        self.is_connected = False
        
    def connect(self) -> bool:
        """
        Подключение к устройству
        
        Returns:
            bool: True если подключение успешно
        """
        try:
            # Получение списка устройств
            if not self.device_id:
                devices = self.get_devices()
                if not devices:
                    logger.error("Нет доступных устройств")
                    return False
                self.device_id = devices[0]
                
            # Подключение через uiautomator2
            self.device = u2.connect(self.device_id)
            
            # Проверка подключения
            info = self.device.info
            logger.info(f"Подключено к устройству: {info}")
            
            # Получение размера экрана
            self.screen_size = self.get_screen_size()
            logger.info(f"Размер экрана: {self.screen_size}")
            
            self.is_connected = True
            return True
            
        except Exception as e:
            logger.error(f"Ошибка подключения к устройству: {e}")
            return False
            
    def get_devices(self) -> List[str]:
        """
        Получение списка подключенных устройств
        
        Returns:
            List[str]: Список ID устройств
        """
        try:
            result = subprocess.run(['adb', 'devices'], 
                                  capture_output=True, text=True, check=True)
            
            devices = []
            lines = result.stdout.strip().split('\n')[1:]  # Пропускаем заголовок
            
            for line in lines:
                if '\tdevice' in line:
                    device_id = line.split('\t')[0]
                    devices.append(device_id)
                    
            return devices
            
        except subprocess.CalledProcessError as e:
            logger.error(f"Ошибка получения списка устройств: {e}")
            return []
            
    def get_screen_size(self) -> Tuple[int, int]:
        """
        Получение размера экрана устройства
        
        Returns:
            Tuple[int, int]: Ширина и высота экрана
        """
        try:
            info = self.device.info
            return info['displayWidth'], info['displayHeight']
        except Exception as e:
            logger.error(f"Ошибка получения размера экрана: {e}")
            return 1080, 1920  # Значение по умолчанию
            
    def screenshot(self) -> Optional[np.ndarray]:
        """
        Получение скриншота экрана
        
        Returns:
            Optional[np.ndarray]: Изображение в формате OpenCV
        """
        try:
            screenshot = self.device.screenshot()
            # Конвертация PIL в OpenCV формат
            img_array = np.array(screenshot)
            # Конвертация RGB в BGR для OpenCV
            img_bgr = cv2.cvtColor(img_array, cv2.COLOR_RGB2BGR)
            return img_bgr
        except Exception as e:
            logger.error(f"Ошибка получения скриншота: {e}")
            return None
            
    def find_element_by_image(self, template_path: str, threshold: float = 0.8) -> Optional[Tuple[int, int]]:
        """
        Поиск элемента на экране по изображению
        
        Args:
            template_path: Путь к изображению шаблона
            threshold: Порог совпадения (0.0-1.0)
            
        Returns:
            Optional[Tuple[int, int]]: Координаты центра найденного элемента
        """
        try:
            screen = self.screenshot()
            if screen is None:
                return None
                
            template = cv2.imread(template_path, cv2.IMREAD_COLOR)
            if template is None:
                logger.error(f"Не удалось загрузить шаблон: {template_path}")
                return None
                
            # Поиск шаблона
            result = cv2.matchTemplate(screen, template, cv2.TM_CCOEFF_NORMED)
            min_val, max_val, min_loc, max_loc = cv2.minMaxLoc(result)
            
            if max_val >= threshold:
                # Вычисление центра найденного элемента
                h, w = template.shape[:2]
                center_x = max_loc[0] + w // 2
                center_y = max_loc[1] + h // 2
                return center_x, center_y
            else:
                logger.debug(f"Элемент не найден, максимальное совпадение: {max_val}")
                return None
                
        except Exception as e:
            logger.error(f"Ошибка поиска элемента по изображению: {e}")
            return None
            
    def find_element_by_text(self, text: str, exact_match: bool = False) -> Optional[Tuple[int, int]]:
        """
        Поиск элемента по тексту
        
        Args:
            text: Текст для поиска
            exact_match: Точное совпадение или частичное
            
        Returns:
            Optional[Tuple[int, int]]: Координаты центра элемента
        """
        try:
            if exact_match:
                element = self.device(text=text)
            else:
                element = self.device(textContains=text)
                
            if element.exists:
                info = element.info
                bounds = info['bounds']
                center_x = (bounds['left'] + bounds['right']) // 2
                center_y = (bounds['top'] + bounds['bottom']) // 2
                return center_x, center_y
            else:
                return None
                
        except Exception as e:
            logger.error(f"Ошибка поиска элемента по тексту: {e}")
            return None
            
    def click(self, x: int, y: int, duration: Optional[int] = None, 
              randomize_position: bool = True, randomize_duration: bool = True) -> bool:
        """
        Клик по координатам с рандомизацией
        
        Args:
            x, y: Координаты клика
            duration: Длительность нажатия в миллисекундах
            randomize_position: Рандомизировать позицию клика
            randomize_duration: Рандомизировать длительность
            
        Returns:
            bool: True если клик выполнен успешно
        """
        try:
            # Рандомизация позиции (±5 пикселей)
            if randomize_position:
                x += random.randint(-5, 5)
                y += random.randint(-5, 5)
                
            # Рандомизация длительности
            if duration is None:
                duration = random.randint(150, 300) if randomize_duration else 200
            elif randomize_duration:
                duration += random.randint(-50, 50)
                
            # Ограничение координат размерами экрана
            x = max(0, min(x, self.screen_size[0] - 1))
            y = max(0, min(y, self.screen_size[1] - 1))
            
            # Выполнение клика
            self.device.click(x, y)
            
            # Задержка после клика
            time.sleep(duration / 1000.0)
            
            logger.debug(f"Клик по координатам ({x}, {y}) с длительностью {duration}мс")
            return True
            
        except Exception as e:
            logger.error(f"Ошибка выполнения клика: {e}")
            return False
            
    def click_element_by_text(self, text: str, exact_match: bool = False, 
                            duration: Optional[int] = None) -> bool:
        """
        Клик по элементу найденному по тексту
        
        Args:
            text: Текст элемента
            exact_match: Точное совпадение текста
            duration: Длительность нажатия
            
        Returns:
            bool: True если клик выполнен успешно
        """
        coords = self.find_element_by_text(text, exact_match)
        if coords:
            return self.click(coords[0], coords[1], duration)
        else:
            logger.warning(f"Элемент с текстом '{text}' не найден")
            return False
            
    def click_element_by_image(self, template_path: str, threshold: float = 0.8, 
                             duration: Optional[int] = None) -> bool:
        """
        Клик по элементу найденному по изображению
        
        Args:
            template_path: Путь к изображению шаблона
            threshold: Порог совпадения
            duration: Длительность нажатия
            
        Returns:
            bool: True если клик выполнен успешно
        """
        coords = self.find_element_by_image(template_path, threshold)
        if coords:
            return self.click(coords[0], coords[1], duration)
        else:
            logger.warning(f"Элемент по изображению '{template_path}' не найден")
            return False
            
    def swipe(self, start_x: int, start_y: int, end_x: int, end_y: int, 
              duration: int = 500, randomize: bool = True) -> bool:
        """
        Свайп между двумя точками
        
        Args:
            start_x, start_y: Начальные координаты
            end_x, end_y: Конечные координаты
            duration: Длительность свайпа в миллисекундах
            randomize: Рандомизировать параметры
            
        Returns:
            bool: True если свайп выполнен успешно
        """
        try:
            if randomize:
                # Рандомизация координат
                start_x += random.randint(-10, 10)
                start_y += random.randint(-10, 10)
                end_x += random.randint(-10, 10)
                end_y += random.randint(-10, 10)
                
                # Рандомизация длительности
                duration += random.randint(-100, 100)
                
            # Ограничение координат
            start_x = max(0, min(start_x, self.screen_size[0] - 1))
            start_y = max(0, min(start_y, self.screen_size[1] - 1))
            end_x = max(0, min(end_x, self.screen_size[0] - 1))
            end_y = max(0, min(end_y, self.screen_size[1] - 1))
            
            # Выполнение свайпа
            self.device.swipe(start_x, start_y, end_x, end_y, duration=duration/1000.0)
            
            logger.debug(f"Свайп от ({start_x}, {start_y}) до ({end_x}, {end_y})")
            return True
            
        except Exception as e:
            logger.error(f"Ошибка выполнения свайпа: {e}")
            return False
            
    def scroll_down(self, distance: int = 500, duration: int = 500) -> bool:
        """
        Скролл вниз
        
        Args:
            distance: Расстояние скролла в пикселях
            duration: Длительность скролла
            
        Returns:
            bool: True если скролл выполнен успешно
        """
        center_x = self.screen_size[0] // 2
        start_y = self.screen_size[1] // 2 + distance // 2
        end_y = self.screen_size[1] // 2 - distance // 2
        
        return self.swipe(center_x, start_y, center_x, end_y, duration)
        
    def scroll_up(self, distance: int = 500, duration: int = 500) -> bool:
        """
        Скролл вверх
        
        Args:
            distance: Расстояние скролла в пикселях
            duration: Длительность скролла
            
        Returns:
            bool: True если скролл выполнен успешно
        """
        center_x = self.screen_size[0] // 2
        start_y = self.screen_size[1] // 2 - distance // 2
        end_y = self.screen_size[1] // 2 + distance // 2
        
        return self.swipe(center_x, start_y, center_x, end_y, duration)
        
    def type_text(self, text: str, randomize_timing: bool = True) -> bool:
        """
        Ввод текста с рандомизацией скорости печати
        
        Args:
            text: Текст для ввода
            randomize_timing: Рандомизировать скорость печати
            
        Returns:
            bool: True если ввод выполнен успешно
        """
        try:
            if randomize_timing:
                # Ввод по символам с рандомными задержками
                for char in text:
                    self.device.send_keys(char)
                    time.sleep(random.uniform(0.05, 0.15))
            else:
                self.device.send_keys(text)
                
            logger.debug(f"Введен текст: {text[:20]}...")
            return True
            
        except Exception as e:
            logger.error(f"Ошибка ввода текста: {e}")
            return False
            
    def clear_text_field(self) -> bool:
        """
        Очистка текстового поля (Ctrl+A + Delete)
        
        Returns:
            bool: True если очистка выполнена успешно
        """
        try:
            # Выделение всего текста
            self.device.send_keys("^a")
            time.sleep(0.1)
            
            # Удаление
            self.device.send_keys("{DEL}")
            time.sleep(0.1)
            
            return True
            
        except Exception as e:
            logger.error(f"Ошибка очистки текстового поля: {e}")
            return False
            
    def press_back(self) -> bool:
        """
        Нажатие кнопки "Назад"
        
        Returns:
            bool: True если нажатие выполнено успешно
        """
        try:
            self.device.press("back")
            time.sleep(0.5)
            return True
        except Exception as e:
            logger.error(f"Ошибка нажатия кнопки назад: {e}")
            return False
            
    def press_home(self) -> bool:
        """
        Нажатие кнопки "Домой"
        
        Returns:
            bool: True если нажатие выполнено успешно
        """
        try:
            self.device.press("home")
            time.sleep(0.5)
            return True
        except Exception as e:
            logger.error(f"Ошибка нажатия кнопки домой: {e}")
            return False
            
    def open_app(self, package_name: str) -> bool:
        """
        Запуск приложения по имени пакета
        
        Args:
            package_name: Имя пакета приложения
            
        Returns:
            bool: True если запуск выполнен успешно
        """
        try:
            self.device.app_start(package_name)
            time.sleep(3)  # Ждем запуска приложения
            return True
        except Exception as e:
            logger.error(f"Ошибка запуска приложения {package_name}: {e}")
            return False
            
    def close_app(self, package_name: str) -> bool:
        """
        Закрытие приложения
        
        Args:
            package_name: Имя пакета приложения
            
        Returns:
            bool: True если закрытие выполнено успешно
        """
        try:
            self.device.app_stop(package_name)
            time.sleep(1)
            return True
        except Exception as e:
            logger.error(f"Ошибка закрытия приложения {package_name}: {e}")
            return False
            
    def clear_app_data(self, package_name: str) -> bool:
        """
        Очистка данных приложения
        
        Args:
            package_name: Имя пакета приложения
            
        Returns:
            bool: True если очистка выполнена успешно
        """
        try:
            # Остановка приложения
            self.close_app(package_name)
            
            # Очистка данных через ADB
            cmd = f'adb -s {self.device_id} shell pm clear {package_name}'
            result = subprocess.run(cmd.split(), capture_output=True, text=True)
            
            if result.returncode == 0:
                logger.info(f"Данные приложения {package_name} очищены")
                return True
            else:
                logger.error(f"Ошибка очистки данных: {result.stderr}")
                return False
                
        except Exception as e:
            logger.error(f"Ошибка очистки данных приложения: {e}")
            return False
            
    def wait_for_element(self, text: str = None, image_path: str = None, 
                        timeout: int = 10, exact_match: bool = False) -> bool:
        """
        Ожидание появления элемента на экране
        
        Args:
            text: Текст элемента для ожидания
            image_path: Путь к изображению элемента
            timeout: Таймаут ожидания в секундах
            exact_match: Точное совпадение текста
            
        Returns:
            bool: True если элемент появился
        """
        start_time = time.time()
        
        while time.time() - start_time < timeout:
            if text:
                if self.find_element_by_text(text, exact_match):
                    return True
            elif image_path:
                if self.find_element_by_image(image_path):
                    return True
                    
            time.sleep(0.5)
            
        logger.warning(f"Элемент не найден за {timeout} секунд")
        return False
        
    def random_delay(self, min_seconds: float = 1.0, max_seconds: float = 3.0):
        """
        Случайная задержка
        
        Args:
            min_seconds: Минимальная задержка
            max_seconds: Максимальная задержка
        """
        delay = random.uniform(min_seconds, max_seconds)
        time.sleep(delay)
        logger.debug(f"Задержка: {delay:.2f} секунд")
        
    def get_current_app(self) -> Optional[str]:
        """
        Получение имени текущего активного приложения
        
        Returns:
            Optional[str]: Имя пакета текущего приложения
        """
        try:
            info = self.device.app_current()
            return info['package']
        except Exception as e:
            logger.error(f"Ошибка получения текущего приложения: {e}")
            return None
            
    def is_app_running(self, package_name: str) -> bool:
        """
        Проверка запущено ли приложение
        
        Args:
            package_name: Имя пакета приложения
            
        Returns:
            bool: True если приложение запущено
        """
        try:
            current_app = self.get_current_app()
            return current_app == package_name
        except Exception as e:
            logger.error(f"Ошибка проверки запуска приложения: {e}")
            return False
            
    def disconnect(self):
        """Отключение от устройства"""
        try:
            if self.device:
                # Закрытие соединения с uiautomator2
                self.device = None
                self.is_connected = False
                logger.info("Отключено от устройства")
        except Exception as e:
            logger.error(f"Ошибка отключения: {e}")
            
    def __del__(self):
        """Деструктор - автоматическое отключение"""
        self.disconnect()