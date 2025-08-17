#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Генератор случайных данных для создания аккаунтов Instagram
Генерирует имена, фамилии, даты рождения, логины, пароли, описания профилей
"""

import random
import string
import datetime
import logging
import json
import os
from typing import List, Dict, Tuple, Optional
from faker import Faker
from dataclasses import dataclass

logger = logging.getLogger(__name__)

@dataclass
class UserProfile:
    """Профиль пользователя"""
    first_name: str
    last_name: str
    username: str
    password: str
    birth_date: datetime.date
    bio: str
    email: str = ""
    phone: str = ""

class DataGenerator:
    """Генератор случайных данных для аккаунтов"""
    
    def __init__(self, locale: str = 'en_US'):
        """
        Инициализация генератора
        
        Args:
            locale: Локаль для генерации данных
        """
        self.fake = Faker(locale)
        self.used_usernames = set()
        self.used_emails = set()
        
        # Загрузка дополнительных данных
        self._load_bio_templates()
        self._load_username_patterns()
        
    def _load_bio_templates(self):
        """Загрузка шаблонов описаний профилей"""
        self.bio_templates = [
            # Простые описания
            "Just living life 🌟",
            "Dream big ✨",
            "Making memories 📸",
            "Living my best life 💫",
            "Good vibes only ☀️",
            "Stay positive 🌈",
            "Life is beautiful 🌸",
            "Adventure awaits 🗺️",
            "Creating my own sunshine ☀️",
            "Blessed and grateful 🙏",
            
            # Описания с интересами
            "Coffee lover ☕ | Travel enthusiast 🌍",
            "Fitness addict 💪 | Healthy lifestyle 🥗",
            "Music lover 🎵 | Concert goer 🎤",
            "Foodie 🍕 | Always hungry 😋",
            "Book worm 📚 | Tea lover 🍵",
            "Art enthusiast 🎨 | Creative soul ✨",
            "Nature lover 🌲 | Hiking adventures 🥾",
            "Dog lover 🐕 | Animal rights activist 🐾",
            "Photography 📷 | Capturing moments 📸",
            "Yoga practitioner 🧘‍♀️ | Mindfulness 🕯️",
            
            # Мотивационные
            "Turning dreams into reality ✨",
            "Work hard, dream big 💪",
            "Creating my own path 🛤️",
            "Chasing goals, not people 🎯",
            "Building my empire 👑",
            "Success is my only option 🚀",
            "Making it happen 💫",
            "Living with purpose 🎯",
            "Grinding for greatness 💎",
            "Never giving up 🔥",
            
            # Личностные
            "Introvert with extrovert moments 😊",
            "Perfectly imperfect 💫",
            "Sarcasm is my second language 😏",
            "Professional overthinker 🤔",
            "Powered by coffee and good vibes ☕",
            "Collecting moments, not things 📸",
            "Dancing through life 💃",
            "Spreading kindness everywhere 💕",
            "Living in the moment 🌟",
            "Making every day count ⭐",
        ]
        
        # Эмодзи для случайного добавления
        self.emojis = [
            "😊", "😍", "🥰", "😎", "🤗", "😋", "🤩", "😇", "🙃", "😌",
            "🌟", "✨", "💫", "⭐", "🌈", "☀️", "🌙", "💖", "💕", "💗",
            "🔥", "💪", "🙌", "👑", "💎", "🚀", "🎯", "🎉", "🎊", "🌸",
            "🌺", "🌻", "🌷", "🌹", "🍀", "🌿", "🌱", "🌊", "⚡", "🎨",
            "📸", "🎵", "🎶", "☕", "🍕", "🍰", "🧘‍♀️", "🏃‍♀️", "💃", "🕺"
        ]
        
    def _load_username_patterns(self):
        """Загрузка паттернов для генерации username'ов"""
        self.username_patterns = [
            "{first_name}_{last_name}",
            "{first_name}{last_name}",
            "{first_name}_{last_name}{number}",
            "{first_name}{number}",
            "{last_name}_{first_name}",
            "{first_name}.{last_name}",
            "{first_name}_{number}",
            "{last_name}{number}",
            "_{first_name}_{last_name}_",
            "{first_name}_{last_name}_{number}",
            "{adjective}_{first_name}",
            "{first_name}_{adjective}",
            "{adjective}{first_name}{number}",
            "the_{first_name}_{last_name}",
            "{first_name}_official",
            "real_{first_name}",
            "{first_name}_${number}",
            "x{first_name}x",
            "{first_name}_{word}",
            "{word}_{first_name}",
        ]
        
        self.adjectives = [
            "cool", "real", "true", "official", "original", "awesome", "super", 
            "mega", "ultra", "best", "top", "pro", "elite", "prime", "max",
            "epic", "legend", "boss", "king", "queen", "star", "diamond",
            "golden", "silver", "royal", "supreme", "ultimate", "perfect"
        ]
        
        self.words = [
            "life", "world", "dream", "star", "moon", "sun", "sky", "ocean",
            "fire", "ice", "storm", "thunder", "lightning", "wind", "earth",
            "music", "art", "love", "peace", "joy", "hope", "faith", "soul",
            "heart", "mind", "spirit", "energy", "power", "force", "magic"
        ]
        
    def generate_name(self) -> Tuple[str, str]:
        """
        Генерация имени и фамилии
        
        Returns:
            Tuple[str, str]: Имя и фамилия
        """
        first_name = self.fake.first_name()
        last_name = self.fake.last_name()
        return first_name, last_name
        
    def generate_username(self, first_name: str = None, last_name: str = None, 
                         max_attempts: int = 10) -> str:
        """
        Генерация уникального username
        
        Args:
            first_name: Имя для использования в username
            last_name: Фамилия для использования в username
            max_attempts: Максимальное количество попыток
            
        Returns:
            str: Уникальный username
        """
        if not first_name or not last_name:
            first_name, last_name = self.generate_name()
            
        # Нормализация имен
        first_name = first_name.lower().replace(" ", "")
        last_name = last_name.lower().replace(" ", "")
        
        for attempt in range(max_attempts):
            # Выбор случайного паттерна
            pattern = random.choice(self.username_patterns)
            
            # Подстановка значений
            username = pattern.format(
                first_name=first_name,
                last_name=last_name,
                number=random.randint(1, 9999),
                adjective=random.choice(self.adjectives),
                word=random.choice(self.words)
            )
            
            # Очистка и валидация
            username = self._clean_username(username)
            
            # Проверка уникальности
            if username not in self.used_usernames and len(username) >= 3:
                self.used_usernames.add(username)
                return username
                
        # Если не удалось сгенерировать уникальный, добавляем случайные символы
        base_username = f"{first_name}_{last_name}"
        username = f"{base_username}_{random.randint(10000, 99999)}"
        username = self._clean_username(username)
        self.used_usernames.add(username)
        
        return username
        
    def _clean_username(self, username: str) -> str:
        """
        Очистка username от недопустимых символов
        
        Args:
            username: Исходный username
            
        Returns:
            str: Очищенный username
        """
        # Удаление недопустимых символов
        allowed_chars = string.ascii_lowercase + string.digits + "._"
        username = ''.join(char for char in username.lower() if char in allowed_chars)
        
        # Удаление множественных точек и подчеркиваний
        while '..' in username:
            username = username.replace('..', '.')
        while '__' in username:
            username = username.replace('__', '_')
            
        # Удаление точек и подчеркиваний в начале и конце
        username = username.strip('._')
        
        # Ограничение длины
        if len(username) > 30:
            username = username[:30]
            
        return username
        
    def generate_password(self, length: int = 12, complexity: str = "medium") -> str:
        """
        Генерация пароля
        
        Args:
            length: Длина пароля
            complexity: Сложность (low, medium, high)
            
        Returns:
            str: Сгенерированный пароль
        """
        if complexity == "low":
            chars = string.ascii_lowercase + string.digits
        elif complexity == "medium":
            chars = string.ascii_letters + string.digits
        else:  # high
            chars = string.ascii_letters + string.digits + "!@#$%^&*"
            
        password = ''.join(random.choice(chars) for _ in range(length))
        
        # Обеспечение минимальной сложности для medium и high
        if complexity in ["medium", "high"]:
            if not any(c.isupper() for c in password):
                password = password[:-1] + random.choice(string.ascii_uppercase)
            if not any(c.islower() for c in password):
                password = password[:-1] + random.choice(string.ascii_lowercase)
            if not any(c.isdigit() for c in password):
                password = password[:-1] + random.choice(string.digits)
                
        return password
        
    def generate_birth_date(self, min_age: int = 18, max_age: int = 35) -> datetime.date:
        """
        Генерация даты рождения
        
        Args:
            min_age: Минимальный возраст
            max_age: Максимальный возраст
            
        Returns:
            datetime.date: Дата рождения
        """
        today = datetime.date.today()
        start_date = today - datetime.timedelta(days=max_age * 365)
        end_date = today - datetime.timedelta(days=min_age * 365)
        
        return self.fake.date_between(start_date=start_date, end_date=end_date)
        
    def generate_bio(self, style: str = "random") -> str:
        """
        Генерация описания профиля
        
        Args:
            style: Стиль описания (random, simple, interests, motivational, personal)
            
        Returns:
            str: Описание профиля
        """
        if style == "random":
            bio = random.choice(self.bio_templates)
        elif style == "simple":
            simple_bios = [bio for bio in self.bio_templates if len(bio.split()) <= 4]
            bio = random.choice(simple_bios)
        elif style == "interests":
            interest_bios = [bio for bio in self.bio_templates if "|" in bio]
            bio = random.choice(interest_bios)
        elif style == "motivational":
            motivational_keywords = ["dream", "goal", "success", "work", "grind"]
            motivational_bios = [bio for bio in self.bio_templates 
                               if any(word in bio.lower() for word in motivational_keywords)]
            bio = random.choice(motivational_bios)
        elif style == "personal":
            personal_keywords = ["introvert", "overthinker", "perfectly", "sarcasm"]
            personal_bios = [bio for bio in self.bio_templates 
                           if any(word in bio.lower() for word in personal_keywords)]
            bio = random.choice(personal_bios)
        else:
            bio = random.choice(self.bio_templates)
            
        # Случайное добавление дополнительного эмодзи
        if random.random() < 0.3:
            bio += f" {random.choice(self.emojis)}"
            
        return bio
        
    def generate_email(self, username: str = None, domain: str = None) -> str:
        """
        Генерация email адреса
        
        Args:
            username: Username для использования в email
            domain: Домен для email
            
        Returns:
            str: Email адрес
        """
        if not username:
            username = self.fake.user_name()
            
        if not domain:
            domains = [
                "gmail.com", "yahoo.com", "hotmail.com", "outlook.com",
                "icloud.com", "mail.com", "protonmail.com", "tutanota.com"
            ]
            domain = random.choice(domains)
            
        # Создание уникального email
        base_email = f"{username}@{domain}"
        counter = 1
        
        while base_email in self.used_emails:
            base_email = f"{username}{counter}@{domain}"
            counter += 1
            
        self.used_emails.add(base_email)
        return base_email
        
    def generate_phone(self, country_code: str = "+1") -> str:
        """
        Генерация номера телефона
        
        Args:
            country_code: Код страны
            
        Returns:
            str: Номер телефона
        """
        if country_code == "+1":  # США/Канада
            area_code = random.randint(200, 999)
            exchange = random.randint(200, 999)
            number = random.randint(1000, 9999)
            return f"{country_code}{area_code}{exchange}{number}"
        elif country_code == "+44":  # Великобритания
            return f"{country_code}{random.randint(7000000000, 7999999999)}"
        elif country_code == "+49":  # Германия
            return f"{country_code}{random.randint(1500000000, 1799999999)}"
        else:
            # Общий формат
            return f"{country_code}{random.randint(1000000000, 9999999999)}"
            
    def generate_profile(self, username_style: str = "random", 
                        bio_style: str = "random",
                        password_complexity: str = "medium") -> UserProfile:
        """
        Генерация полного профиля пользователя
        
        Args:
            username_style: Стиль username
            bio_style: Стиль описания
            password_complexity: Сложность пароля
            
        Returns:
            UserProfile: Полный профиль пользователя
        """
        first_name, last_name = self.generate_name()
        username = self.generate_username(first_name, last_name)
        password = self.generate_password(complexity=password_complexity)
        birth_date = self.generate_birth_date()
        bio = self.generate_bio(bio_style)
        email = self.generate_email(username)
        phone = self.generate_phone()
        
        return UserProfile(
            first_name=first_name,
            last_name=last_name,
            username=username,
            password=password,
            birth_date=birth_date,
            bio=bio,
            email=email,
            phone=phone
        )
        
    def generate_multiple_profiles(self, count: int, 
                                 ensure_uniqueness: bool = True) -> List[UserProfile]:
        """
        Генерация нескольких профилей
        
        Args:
            count: Количество профилей
            ensure_uniqueness: Обеспечить уникальность username'ов
            
        Returns:
            List[UserProfile]: Список профилей
        """
        profiles = []
        
        for i in range(count):
            try:
                profile = self.generate_profile()
                profiles.append(profile)
                
                if i % 10 == 0:
                    logger.info(f"Сгенерировано {i + 1}/{count} профилей")
                    
            except Exception as e:
                logger.error(f"Ошибка генерации профиля {i + 1}: {e}")
                continue
                
        logger.info(f"Успешно сгенерировано {len(profiles)} профилей")
        return profiles
        
    def save_profiles_to_file(self, profiles: List[UserProfile], 
                            filename: str = "generated_profiles.json"):
        """
        Сохранение профилей в файл
        
        Args:
            profiles: Список профилей
            filename: Имя файла
        """
        try:
            profiles_data = []
            
            for profile in profiles:
                profile_dict = {
                    'first_name': profile.first_name,
                    'last_name': profile.last_name,
                    'username': profile.username,
                    'password': profile.password,
                    'birth_date': profile.birth_date.isoformat(),
                    'bio': profile.bio,
                    'email': profile.email,
                    'phone': profile.phone
                }
                profiles_data.append(profile_dict)
                
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(profiles_data, f, ensure_ascii=False, indent=2)
                
            logger.info(f"Профили сохранены в файл: {filename}")
            
        except Exception as e:
            logger.error(f"Ошибка сохранения профилей: {e}")
            
    def load_profiles_from_file(self, filename: str) -> List[UserProfile]:
        """
        Загрузка профилей из файла
        
        Args:
            filename: Имя файла
            
        Returns:
            List[UserProfile]: Список профилей
        """
        try:
            if not os.path.exists(filename):
                logger.error(f"Файл не найден: {filename}")
                return []
                
            with open(filename, 'r', encoding='utf-8') as f:
                profiles_data = json.load(f)
                
            profiles = []
            for profile_dict in profiles_data:
                birth_date = datetime.datetime.fromisoformat(
                    profile_dict['birth_date']
                ).date()
                
                profile = UserProfile(
                    first_name=profile_dict['first_name'],
                    last_name=profile_dict['last_name'],
                    username=profile_dict['username'],
                    password=profile_dict['password'],
                    birth_date=birth_date,
                    bio=profile_dict['bio'],
                    email=profile_dict.get('email', ''),
                    phone=profile_dict.get('phone', '')
                )
                profiles.append(profile)
                
                # Добавление в использованные
                self.used_usernames.add(profile.username)
                if profile.email:
                    self.used_emails.add(profile.email)
                    
            logger.info(f"Загружено {len(profiles)} профилей из файла: {filename}")
            return profiles
            
        except Exception as e:
            logger.error(f"Ошибка загрузки профилей: {e}")
            return []
            
    def get_random_country_data(self) -> Dict:
        """
        Получение данных случайной страны для локализации
        
        Returns:
            Dict: Данные страны
        """
        countries = [
            {"name": "United States", "locale": "en_US", "phone_code": "+1"},
            {"name": "Canada", "locale": "en_CA", "phone_code": "+1"},
            {"name": "United Kingdom", "locale": "en_GB", "phone_code": "+44"},
            {"name": "Australia", "locale": "en_AU", "phone_code": "+61"},
            {"name": "Germany", "locale": "de_DE", "phone_code": "+49"},
            {"name": "France", "locale": "fr_FR", "phone_code": "+33"},
            {"name": "Italy", "locale": "it_IT", "phone_code": "+39"},
            {"name": "Spain", "locale": "es_ES", "phone_code": "+34"},
            {"name": "Netherlands", "locale": "nl_NL", "phone_code": "+31"},
            {"name": "Sweden", "locale": "sv_SE", "phone_code": "+46"},
        ]
        
        return random.choice(countries)
        
    def clear_used_data(self):
        """Очистка списков использованных данных"""
        self.used_usernames.clear()
        self.used_emails.clear()
        logger.info("Списки использованных данных очищены")
        
    def get_stats(self) -> Dict:
        """
        Получение статистики генератора
        
        Returns:
            Dict: Статистика
        """
        return {
            'used_usernames_count': len(self.used_usernames),
            'used_emails_count': len(self.used_emails),
            'bio_templates_count': len(self.bio_templates),
            'username_patterns_count': len(self.username_patterns)
        }