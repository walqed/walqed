#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Email API Manager для работы с временными email сервисами
Поддерживает различные провайдеры временных email адресов и получение кодов подтверждения
"""

import requests
import time
import random
import logging
import re
from typing import Dict, List, Optional, Tuple
import json
from dataclasses import dataclass
from enum import Enum

logger = logging.getLogger(__name__)

class EmailProvider(Enum):
    """Поддерживаемые провайдеры временных email"""
    TEMP_MAIL = "temp-mail"
    GUERRILLA_MAIL = "guerrilla-mail"
    MAILDROP = "maildrop"
    TEMP_EMAIL = "temp-email"
    CUSTOM_API = "custom-api"

@dataclass
class EmailAccount:
    """Временный email аккаунт"""
    email: str
    password: str
    provider: EmailProvider
    expires_at: Optional[int] = None
    token: Optional[str] = None

@dataclass
class EmailMessage:
    """Email сообщение"""
    sender: str
    subject: str
    body: str
    received_at: int
    message_id: str

class EmailAPIManager:
    """Менеджер для работы с временными email сервисами"""
    
    def __init__(self, provider: EmailProvider = EmailProvider.TEMP_MAIL,
                 api_key: Optional[str] = None, custom_api_url: Optional[str] = None):
        """
        Инициализация email API менеджера
        
        Args:
            provider: Провайдер временных email
            api_key: API ключ для сервиса
            custom_api_url: URL для пользовательского API
        """
        self.provider = provider
        self.api_key = api_key
        self.custom_api_url = custom_api_url
        self.session = requests.Session()
        self.active_accounts = {}
        
        # Настройка заголовков
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
        
    def create_email_account(self) -> Optional[EmailAccount]:
        """
        Создание нового временного email аккаунта
        
        Returns:
            Optional[EmailAccount]: Созданный email аккаунт
        """
        try:
            if self.provider == EmailProvider.TEMP_MAIL:
                return self._create_temp_mail_account()
            elif self.provider == EmailProvider.GUERRILLA_MAIL:
                return self._create_guerrilla_mail_account()
            elif self.provider == EmailProvider.MAILDROP:
                return self._create_maildrop_account()
            elif self.provider == EmailProvider.TEMP_EMAIL:
                return self._create_temp_email_account()
            elif self.provider == EmailProvider.CUSTOM_API:
                return self._create_custom_api_account()
            else:
                logger.error(f"Неподдерживаемый провайдер: {self.provider}")
                return None
                
        except Exception as e:
            logger.error(f"Ошибка создания email аккаунта: {e}")
            return None
            
    def _create_temp_mail_account(self) -> Optional[EmailAccount]:
        """Создание аккаунта через Temp-Mail API"""
        try:
            # Получение доступных доменов
            domains_response = requests.get("https://api.temp-mail.org/request/domains/format/json")
            if domains_response.status_code != 200:
                logger.error("Не удалось получить домены temp-mail")
                return None
                
            domains = domains_response.json()
            if not domains:
                logger.error("Нет доступных доменов")
                return None
                
            # Генерация случайного email
            username = ''.join(random.choices('abcdefghijklmnopqrstuvwxyz0123456789', k=10))
            domain = random.choice(domains)
            email = f"{username}{domain}"
            
            # Создание аккаунта (temp-mail не требует явного создания)
            account = EmailAccount(
                email=email,
                password="",  # temp-mail не использует пароли
                provider=EmailProvider.TEMP_MAIL,
                expires_at=int(time.time()) + 3600  # 1 час
            )
            
            self.active_accounts[email] = account
            logger.info(f"Создан temp-mail аккаунт: {email}")
            
            return account
            
        except Exception as e:
            logger.error(f"Ошибка создания temp-mail аккаунта: {e}")
            return None
            
    def _create_guerrilla_mail_account(self) -> Optional[EmailAccount]:
        """Создание аккаунта через Guerrilla Mail API"""
        try:
            # Получение случайного email
            response = requests.get("https://api.guerrillamail.com/ajax.php?f=get_email_address")
            if response.status_code != 200:
                logger.error("Не удалось создать guerrilla-mail аккаунт")
                return None
                
            data = response.json()
            email = data.get('email_addr')
            sid_token = data.get('sid_token')
            
            if not email or not sid_token:
                logger.error("Неверный ответ от guerrilla-mail API")
                return None
                
            account = EmailAccount(
                email=email,
                password="",
                provider=EmailProvider.GUERRILLA_MAIL,
                token=sid_token,
                expires_at=int(time.time()) + 3600
            )
            
            self.active_accounts[email] = account
            logger.info(f"Создан guerrilla-mail аккаунт: {email}")
            
            return account
            
        except Exception as e:
            logger.error(f"Ошибка создания guerrilla-mail аккаунта: {e}")
            return None
            
    def _create_maildrop_account(self) -> Optional[EmailAccount]:
        """Создание аккаунта через Maildrop"""
        try:
            # Maildrop не требует регистрации, можно использовать любой email @maildrop.cc
            username = ''.join(random.choices('abcdefghijklmnopqrstuvwxyz0123456789', k=12))
            email = f"{username}@maildrop.cc"
            
            account = EmailAccount(
                email=email,
                password="",
                provider=EmailProvider.MAILDROP,
                expires_at=int(time.time()) + 86400  # 24 часа
            )
            
            self.active_accounts[email] = account
            logger.info(f"Создан maildrop аккаунт: {email}")
            
            return account
            
        except Exception as e:
            logger.error(f"Ошибка создания maildrop аккаунта: {e}")
            return None
            
    def _create_temp_email_account(self) -> Optional[EmailAccount]:
        """Создание аккаунта через Temp-Email.org"""
        try:
            # Генерация случайного email
            username = ''.join(random.choices('abcdefghijklmnopqrstuvwxyz0123456789', k=10))
            domains = ["@temp-email.org", "@tempmail.org", "@tempemails.net"]
            domain = random.choice(domains)
            email = f"{username}{domain}"
            
            account = EmailAccount(
                email=email,
                password="",
                provider=EmailProvider.TEMP_EMAIL,
                expires_at=int(time.time()) + 3600
            )
            
            self.active_accounts[email] = account
            logger.info(f"Создан temp-email аккаунт: {email}")
            
            return account
            
        except Exception as e:
            logger.error(f"Ошибка создания temp-email аккаунта: {e}")
            return None
            
    def _create_custom_api_account(self) -> Optional[EmailAccount]:
        """Создание аккаунта через пользовательский API"""
        try:
            if not self.custom_api_url:
                logger.error("Не указан URL пользовательского API")
                return None
                
            headers = {}
            if self.api_key:
                headers['Authorization'] = f'Bearer {self.api_key}'
                
            response = requests.post(
                f"{self.custom_api_url}/create_email",
                headers=headers,
                timeout=10
            )
            
            if response.status_code != 200:
                logger.error(f"Ошибка пользовательского API: {response.status_code}")
                return None
                
            data = response.json()
            email = data.get('email')
            password = data.get('password', '')
            token = data.get('token')
            
            if not email:
                logger.error("Пользовательский API не вернул email")
                return None
                
            account = EmailAccount(
                email=email,
                password=password,
                provider=EmailProvider.CUSTOM_API,
                token=token,
                expires_at=int(time.time()) + 3600
            )
            
            self.active_accounts[email] = account
            logger.info(f"Создан custom API аккаунт: {email}")
            
            return account
            
        except Exception as e:
            logger.error(f"Ошибка создания custom API аккаунта: {e}")
            return None
            
    def get_messages(self, email_account: EmailAccount, 
                    max_messages: int = 10) -> List[EmailMessage]:
        """
        Получение сообщений для email аккаунта
        
        Args:
            email_account: Email аккаунт
            max_messages: Максимальное количество сообщений
            
        Returns:
            List[EmailMessage]: Список сообщений
        """
        try:
            if email_account.provider == EmailProvider.TEMP_MAIL:
                return self._get_temp_mail_messages(email_account, max_messages)
            elif email_account.provider == EmailProvider.GUERRILLA_MAIL:
                return self._get_guerrilla_mail_messages(email_account, max_messages)
            elif email_account.provider == EmailProvider.MAILDROP:
                return self._get_maildrop_messages(email_account, max_messages)
            elif email_account.provider == EmailProvider.TEMP_EMAIL:
                return self._get_temp_email_messages(email_account, max_messages)
            elif email_account.provider == EmailProvider.CUSTOM_API:
                return self._get_custom_api_messages(email_account, max_messages)
            else:
                logger.error(f"Неподдерживаемый провайдер: {email_account.provider}")
                return []
                
        except Exception as e:
            logger.error(f"Ошибка получения сообщений: {e}")
            return []
            
    def _get_temp_mail_messages(self, account: EmailAccount, max_messages: int) -> List[EmailMessage]:
        """Получение сообщений из Temp-Mail"""
        try:
            # Хеширование email для API
            import hashlib
            email_hash = hashlib.md5(account.email.encode()).hexdigest()
            
            response = requests.get(
                f"https://api.temp-mail.org/request/mail/id/{email_hash}/format/json"
            )
            
            if response.status_code != 200:
                return []
                
            messages_data = response.json()
            if not messages_data:
                return []
                
            messages = []
            for msg_data in messages_data[:max_messages]:
                message = EmailMessage(
                    sender=msg_data.get('mail_from', ''),
                    subject=msg_data.get('mail_subject', ''),
                    body=msg_data.get('mail_text', ''),
                    received_at=int(msg_data.get('mail_timestamp', time.time())),
                    message_id=msg_data.get('mail_id', '')
                )
                messages.append(message)
                
            return messages
            
        except Exception as e:
            logger.error(f"Ошибка получения temp-mail сообщений: {e}")
            return []
            
    def _get_guerrilla_mail_messages(self, account: EmailAccount, max_messages: int) -> List[EmailMessage]:
        """Получение сообщений из Guerrilla Mail"""
        try:
            if not account.token:
                logger.error("Нет токена для guerrilla-mail")
                return []
                
            response = requests.get(
                f"https://api.guerrillamail.com/ajax.php?f=get_email_list&offset=0&sid_token={account.token}"
            )
            
            if response.status_code != 200:
                return []
                
            data = response.json()
            messages_data = data.get('list', [])
            
            messages = []
            for msg_data in messages_data[:max_messages]:
                message = EmailMessage(
                    sender=msg_data.get('mail_from', ''),
                    subject=msg_data.get('mail_subject', ''),
                    body=msg_data.get('mail_excerpt', ''),
                    received_at=int(msg_data.get('mail_timestamp', time.time())),
                    message_id=str(msg_data.get('mail_id', ''))
                )
                messages.append(message)
                
            return messages
            
        except Exception as e:
            logger.error(f"Ошибка получения guerrilla-mail сообщений: {e}")
            return []
            
    def _get_maildrop_messages(self, account: EmailAccount, max_messages: int) -> List[EmailMessage]:
        """Получение сообщений из Maildrop"""
        try:
            username = account.email.split('@')[0]
            response = requests.get(f"https://maildrop.cc/api/inbox/{username}")
            
            if response.status_code != 200:
                return []
                
            messages_data = response.json()
            
            messages = []
            for msg_data in messages_data[:max_messages]:
                message = EmailMessage(
                    sender=msg_data.get('from', ''),
                    subject=msg_data.get('subject', ''),
                    body=msg_data.get('body', ''),
                    received_at=int(time.time()),
                    message_id=msg_data.get('id', '')
                )
                messages.append(message)
                
            return messages
            
        except Exception as e:
            logger.error(f"Ошибка получения maildrop сообщений: {e}")
            return []
            
    def _get_temp_email_messages(self, account: EmailAccount, max_messages: int) -> List[EmailMessage]:
        """Получение сообщений из Temp-Email.org"""
        # Temp-Email.org не предоставляет публичный API, возвращаем пустой список
        return []
        
    def _get_custom_api_messages(self, account: EmailAccount, max_messages: int) -> List[EmailMessage]:
        """Получение сообщений через пользовательский API"""
        try:
            if not self.custom_api_url:
                return []
                
            headers = {}
            if self.api_key:
                headers['Authorization'] = f'Bearer {self.api_key}'
                
            params = {
                'email': account.email,
                'limit': max_messages
            }
            
            if account.token:
                params['token'] = account.token
                
            response = requests.get(
                f"{self.custom_api_url}/get_messages",
                headers=headers,
                params=params,
                timeout=10
            )
            
            if response.status_code != 200:
                return []
                
            messages_data = response.json()
            
            messages = []
            for msg_data in messages_data:
                message = EmailMessage(
                    sender=msg_data.get('sender', ''),
                    subject=msg_data.get('subject', ''),
                    body=msg_data.get('body', ''),
                    received_at=int(msg_data.get('received_at', time.time())),
                    message_id=msg_data.get('id', '')
                )
                messages.append(message)
                
            return messages
            
        except Exception as e:
            logger.error(f"Ошибка получения custom API сообщений: {e}")
            return []
            
    def wait_for_verification_code(self, email_account: EmailAccount, 
                                 sender_pattern: str = "instagram",
                                 timeout: int = 300) -> Optional[str]:
        """
        Ожидание кода подтверждения в email
        
        Args:
            email_account: Email аккаунт
            sender_pattern: Паттерн отправителя для поиска
            timeout: Таймаут ожидания в секундах
            
        Returns:
            Optional[str]: Код подтверждения или None
        """
        try:
            start_time = time.time()
            logger.info(f"Ожидание кода подтверждения для {email_account.email}")
            
            while time.time() - start_time < timeout:
                messages = self.get_messages(email_account, max_messages=5)
                
                for message in messages:
                    # Проверка отправителя
                    if sender_pattern.lower() in message.sender.lower():
                        # Поиск кода в теле сообщения
                        code = self._extract_verification_code(message.body)
                        if code:
                            logger.info(f"Получен код подтверждения: {code}")
                            return code
                            
                # Ожидание перед следующей проверкой
                time.sleep(10)
                
            logger.warning(f"Код подтверждения не получен за {timeout} секунд")
            return None
            
        except Exception as e:
            logger.error(f"Ошибка ожидания кода подтверждения: {e}")
            return None
            
    def _extract_verification_code(self, text: str) -> Optional[str]:
        """
        Извлечение кода подтверждения из текста
        
        Args:
            text: Текст сообщения
            
        Returns:
            Optional[str]: Код подтверждения
        """
        try:
            # Паттерны для поиска кодов подтверждения
            patterns = [
                r'\b(\d{6})\b',  # 6-значный код
                r'\b(\d{5})\b',  # 5-значный код
                r'\b(\d{4})\b',  # 4-значный код
                r'code[:\s]+(\d+)',  # "code: 123456"
                r'verification[:\s]+(\d+)',  # "verification: 123456"
                r'confirm[:\s]+(\d+)',  # "confirm: 123456"
                r'(\d{3}[-\s]\d{3})',  # "123-456" или "123 456"
            ]
            
            for pattern in patterns:
                matches = re.findall(pattern, text, re.IGNORECASE)
                if matches:
                    # Возвращаем первый найденный код
                    code = matches[0].replace('-', '').replace(' ', '')
                    if len(code) >= 4:  # Минимальная длина кода
                        return code
                        
            return None
            
        except Exception as e:
            logger.error(f"Ошибка извлечения кода: {e}")
            return None
            
    def delete_account(self, email_account: EmailAccount) -> bool:
        """
        Удаление email аккаунта
        
        Args:
            email_account: Email аккаунт для удаления
            
        Returns:
            bool: True если удаление успешно
        """
        try:
            # Удаление из активных аккаунтов
            if email_account.email in self.active_accounts:
                del self.active_accounts[email_account.email]
                
            # Некоторые провайдеры поддерживают явное удаление
            if email_account.provider == EmailProvider.CUSTOM_API:
                return self._delete_custom_api_account(email_account)
                
            logger.info(f"Аккаунт {email_account.email} удален из активных")
            return True
            
        except Exception as e:
            logger.error(f"Ошибка удаления аккаунта: {e}")
            return False
            
    def _delete_custom_api_account(self, account: EmailAccount) -> bool:
        """Удаление аккаунта через пользовательский API"""
        try:
            if not self.custom_api_url:
                return True
                
            headers = {}
            if self.api_key:
                headers['Authorization'] = f'Bearer {self.api_key}'
                
            data = {'email': account.email}
            if account.token:
                data['token'] = account.token
                
            response = requests.delete(
                f"{self.custom_api_url}/delete_email",
                headers=headers,
                json=data,
                timeout=10
            )
            
            return response.status_code == 200
            
        except Exception as e:
            logger.error(f"Ошибка удаления custom API аккаунта: {e}")
            return False
            
    def cleanup_expired_accounts(self):
        """Очистка просроченных аккаунтов"""
        try:
            current_time = int(time.time())
            expired_emails = []
            
            for email, account in self.active_accounts.items():
                if account.expires_at and account.expires_at < current_time:
                    expired_emails.append(email)
                    
            for email in expired_emails:
                del self.active_accounts[email]
                logger.info(f"Удален просроченный аккаунт: {email}")
                
            if expired_emails:
                logger.info(f"Очищено {len(expired_emails)} просроченных аккаунтов")
                
        except Exception as e:
            logger.error(f"Ошибка очистки просроченных аккаунтов: {e}")
            
    def get_account_info(self, email: str) -> Optional[EmailAccount]:
        """
        Получение информации об аккаунте
        
        Args:
            email: Email адрес
            
        Returns:
            Optional[EmailAccount]: Информация об аккаунте
        """
        return self.active_accounts.get(email)
        
    def get_active_accounts_count(self) -> int:
        """Получение количества активных аккаунтов"""
        return len(self.active_accounts)
        
    def get_provider_stats(self) -> Dict:
        """Получение статистики по провайдерам"""
        stats = {}
        
        for account in self.active_accounts.values():
            provider = account.provider.value
            if provider not in stats:
                stats[provider] = 0
            stats[provider] += 1
            
        return stats