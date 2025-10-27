#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Account Manager для управления аккаунтами Instagram
Сохранение, загрузка, поиск и управление аккаунтами в SQLite базе данных
"""

import sqlite3
import json
import logging
import os
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
from pathlib import Path
import hashlib

logger = logging.getLogger(__name__)

class AccountManager:
    """Менеджер для управления аккаунтами Instagram"""
    
    def __init__(self, db_path: str = "accounts.db"):
        """
        Инициализация менеджера аккаунтов
        
        Args:
            db_path: Путь к файлу базы данных
        """
        self.db_path = db_path
        self.init_database()
        
    def init_database(self):
        """Инициализация базы данных"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                # Создание таблицы аккаунтов
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS accounts (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        username TEXT UNIQUE NOT NULL,
                        password TEXT NOT NULL,
                        email TEXT,
                        email_password TEXT,
                        first_name TEXT,
                        last_name TEXT,
                        birth_date TEXT,
                        bio TEXT,
                        phone TEXT,
                        reels_url TEXT,
                        avatar_path TEXT,
                        proxy_used TEXT,
                        vpn_location TEXT,
                        registration_ip TEXT,
                        status TEXT DEFAULT 'active',
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        last_login TIMESTAMP,
                        login_count INTEGER DEFAULT 0,
                        failed_logins INTEGER DEFAULT 0,
                        banned_at TIMESTAMP,
                        notes TEXT,
                        metadata TEXT
                    )
                ''')
                
                # Создание таблицы активности
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS account_activity (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        account_id INTEGER,
                        activity_type TEXT NOT NULL,
                        description TEXT,
                        success BOOLEAN DEFAULT 1,
                        timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        metadata TEXT,
                        FOREIGN KEY (account_id) REFERENCES accounts (id)
                    )
                ''')
                
                # Создание таблицы постов
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS posts (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        account_id INTEGER,
                        post_type TEXT DEFAULT 'reel',
                        post_url TEXT,
                        video_path TEXT,
                        caption TEXT,
                        upload_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        views_count INTEGER DEFAULT 0,
                        likes_count INTEGER DEFAULT 0,
                        comments_count INTEGER DEFAULT 0,
                        status TEXT DEFAULT 'active',
                        FOREIGN KEY (account_id) REFERENCES accounts (id)
                    )
                ''')
                
                # Создание индексов для быстрого поиска
                cursor.execute('CREATE INDEX IF NOT EXISTS idx_username ON accounts(username)')
                cursor.execute('CREATE INDEX IF NOT EXISTS idx_email ON accounts(email)')
                cursor.execute('CREATE INDEX IF NOT EXISTS idx_status ON accounts(status)')
                cursor.execute('CREATE INDEX IF NOT EXISTS idx_created_at ON accounts(created_at)')
                cursor.execute('CREATE INDEX IF NOT EXISTS idx_activity_account ON account_activity(account_id)')
                cursor.execute('CREATE INDEX IF NOT EXISTS idx_posts_account ON posts(account_id)')
                
                conn.commit()
                logger.info("База данных аккаунтов инициализирована")
                
        except Exception as e:
            logger.error(f"Ошибка инициализации базы данных: {e}")
            
    def save_account(self, account_data: Dict[str, Any]) -> bool:
        """
        Сохранение аккаунта в базу данных
        
        Args:
            account_data: Данные аккаунта
            
        Returns:
            bool: True если сохранение успешно
        """
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                # Подготовка данных
                metadata = {}
                if 'metadata' in account_data:
                    metadata = account_data['metadata']
                    
                # Добавление временной метки
                current_time = datetime.now().isoformat()
                
                cursor.execute('''
                    INSERT OR REPLACE INTO accounts (
                        username, password, email, email_password, first_name, last_name,
                        birth_date, bio, phone, reels_url, avatar_path, proxy_used,
                        vpn_location, registration_ip, status, created_at, notes, metadata
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    account_data.get('username', ''),
                    account_data.get('password', ''),
                    account_data.get('email', ''),
                    account_data.get('email_password', ''),
                    account_data.get('first_name', ''),
                    account_data.get('last_name', ''),
                    account_data.get('birth_date', ''),
                    account_data.get('bio', ''),
                    account_data.get('phone', ''),
                    account_data.get('reels_url', ''),
                    account_data.get('avatar_path', ''),
                    account_data.get('proxy_used', ''),
                    account_data.get('vpn_location', ''),
                    account_data.get('registration_ip', ''),
                    account_data.get('status', 'active'),
                    account_data.get('created_at', current_time),
                    account_data.get('notes', ''),
                    json.dumps(metadata)
                ))
                
                conn.commit()
                logger.info(f"Аккаунт {account_data.get('username')} сохранен")
                return True
                
        except Exception as e:
            logger.error(f"Ошибка сохранения аккаунта: {e}")
            return False
            
    def get_account(self, username: str) -> Optional[Dict[str, Any]]:
        """
        Получение аккаунта по username
        
        Args:
            username: Username аккаунта
            
        Returns:
            Optional[Dict[str, Any]]: Данные аккаунта или None
        """
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.row_factory = sqlite3.Row
                cursor = conn.cursor()
                
                cursor.execute('SELECT * FROM accounts WHERE username = ?', (username,))
                row = cursor.fetchone()
                
                if row:
                    account = dict(row)
                    # Парсинг JSON метаданных
                    if account['metadata']:
                        try:
                            account['metadata'] = json.loads(account['metadata'])
                        except:
                            account['metadata'] = {}
                    else:
                        account['metadata'] = {}
                        
                    return account
                    
                return None
                
        except Exception as e:
            logger.error(f"Ошибка получения аккаунта {username}: {e}")
            return None
            
    def get_all_accounts(self, status: Optional[str] = None, 
                        limit: Optional[int] = None) -> List[Dict[str, Any]]:
        """
        Получение всех аккаунтов
        
        Args:
            status: Фильтр по статусу (active, banned, suspended)
            limit: Максимальное количество аккаунтов
            
        Returns:
            List[Dict[str, Any]]: Список аккаунтов
        """
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.row_factory = sqlite3.Row
                cursor = conn.cursor()
                
                query = 'SELECT * FROM accounts'
                params = []
                
                if status:
                    query += ' WHERE status = ?'
                    params.append(status)
                    
                query += ' ORDER BY created_at DESC'
                
                if limit:
                    query += ' LIMIT ?'
                    params.append(limit)
                    
                cursor.execute(query, params)
                rows = cursor.fetchall()
                
                accounts = []
                for row in rows:
                    account = dict(row)
                    # Парсинг JSON метаданных
                    if account['metadata']:
                        try:
                            account['metadata'] = json.loads(account['metadata'])
                        except:
                            account['metadata'] = {}
                    else:
                        account['metadata'] = {}
                        
                    accounts.append(account)
                    
                return accounts
                
        except Exception as e:
            logger.error(f"Ошибка получения списка аккаунтов: {e}")
            return []
            
    def update_account(self, username: str, updates: Dict[str, Any]) -> bool:
        """
        Обновление данных аккаунта
        
        Args:
            username: Username аккаунта
            updates: Словарь с обновлениями
            
        Returns:
            bool: True если обновление успешно
        """
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                # Построение запроса обновления
                set_clauses = []
                params = []
                
                for key, value in updates.items():
                    if key == 'metadata':
                        value = json.dumps(value)
                    set_clauses.append(f"{key} = ?")
                    params.append(value)
                    
                params.append(username)
                
                query = f"UPDATE accounts SET {', '.join(set_clauses)} WHERE username = ?"
                cursor.execute(query, params)
                
                if cursor.rowcount > 0:
                    conn.commit()
                    logger.info(f"Аккаунт {username} обновлен")
                    return True
                else:
                    logger.warning(f"Аккаунт {username} не найден для обновления")
                    return False
                    
        except Exception as e:
            logger.error(f"Ошибка обновления аккаунта {username}: {e}")
            return False
            
    def delete_account(self, username: str) -> bool:
        """
        Удаление аккаунта
        
        Args:
            username: Username аккаунта
            
        Returns:
            bool: True если удаление успешно
        """
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                # Получение ID аккаунта
                cursor.execute('SELECT id FROM accounts WHERE username = ?', (username,))
                row = cursor.fetchone()
                
                if row:
                    account_id = row[0]
                    
                    # Удаление связанных данных
                    cursor.execute('DELETE FROM account_activity WHERE account_id = ?', (account_id,))
                    cursor.execute('DELETE FROM posts WHERE account_id = ?', (account_id,))
                    cursor.execute('DELETE FROM accounts WHERE id = ?', (account_id,))
                    
                    conn.commit()
                    logger.info(f"Аккаунт {username} удален")
                    return True
                else:
                    logger.warning(f"Аккаунт {username} не найден")
                    return False
                    
        except Exception as e:
            logger.error(f"Ошибка удаления аккаунта {username}: {e}")
            return False
            
    def log_activity(self, username: str, activity_type: str, 
                    description: str = "", success: bool = True,
                    metadata: Optional[Dict] = None) -> bool:
        """
        Логирование активности аккаунта
        
        Args:
            username: Username аккаунта
            activity_type: Тип активности (login, post, registration, etc.)
            description: Описание активности
            success: Успешность операции
            metadata: Дополнительные метаданные
            
        Returns:
            bool: True если логирование успешно
        """
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                # Получение ID аккаунта
                cursor.execute('SELECT id FROM accounts WHERE username = ?', (username,))
                row = cursor.fetchone()
                
                if not row:
                    logger.warning(f"Аккаунт {username} не найден для логирования")
                    return False
                    
                account_id = row[0]
                
                # Сохранение активности
                cursor.execute('''
                    INSERT INTO account_activity (
                        account_id, activity_type, description, success, metadata
                    ) VALUES (?, ?, ?, ?, ?)
                ''', (
                    account_id,
                    activity_type,
                    description,
                    success,
                    json.dumps(metadata or {})
                ))
                
                # Обновление счетчиков в основной таблице
                if activity_type == 'login':
                    if success:
                        cursor.execute('''
                            UPDATE accounts 
                            SET login_count = login_count + 1, 
                                last_login = CURRENT_TIMESTAMP,
                                failed_logins = 0
                            WHERE id = ?
                        ''', (account_id,))
                    else:
                        cursor.execute('''
                            UPDATE accounts 
                            SET failed_logins = failed_logins + 1
                            WHERE id = ?
                        ''', (account_id,))
                        
                conn.commit()
                return True
                
        except Exception as e:
            logger.error(f"Ошибка логирования активности для {username}: {e}")
            return False
            
    def add_post(self, username: str, post_data: Dict[str, Any]) -> bool:
        """
        Добавление поста для аккаунта
        
        Args:
            username: Username аккаунта
            post_data: Данные поста
            
        Returns:
            bool: True если добавление успешно
        """
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                # Получение ID аккаунта
                cursor.execute('SELECT id FROM accounts WHERE username = ?', (username,))
                row = cursor.fetchone()
                
                if not row:
                    logger.warning(f"Аккаунт {username} не найден")
                    return False
                    
                account_id = row[0]
                
                cursor.execute('''
                    INSERT INTO posts (
                        account_id, post_type, post_url, video_path, caption,
                        views_count, likes_count, comments_count, status
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    account_id,
                    post_data.get('post_type', 'reel'),
                    post_data.get('post_url', ''),
                    post_data.get('video_path', ''),
                    post_data.get('caption', ''),
                    post_data.get('views_count', 0),
                    post_data.get('likes_count', 0),
                    post_data.get('comments_count', 0),
                    post_data.get('status', 'active')
                ))
                
                conn.commit()
                logger.info(f"Пост добавлен для аккаунта {username}")
                return True
                
        except Exception as e:
            logger.error(f"Ошибка добавления поста для {username}: {e}")
            return False
            
    def get_account_posts(self, username: str) -> List[Dict[str, Any]]:
        """
        Получение постов аккаунта
        
        Args:
            username: Username аккаунта
            
        Returns:
            List[Dict[str, Any]]: Список постов
        """
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.row_factory = sqlite3.Row
                cursor = conn.cursor()
                
                cursor.execute('''
                    SELECT p.* FROM posts p
                    JOIN accounts a ON p.account_id = a.id
                    WHERE a.username = ?
                    ORDER BY p.upload_timestamp DESC
                ''', (username,))
                
                return [dict(row) for row in cursor.fetchall()]
                
        except Exception as e:
            logger.error(f"Ошибка получения постов для {username}: {e}")
            return []
            
    def get_account_activity(self, username: str, 
                           activity_type: Optional[str] = None,
                           limit: int = 50) -> List[Dict[str, Any]]:
        """
        Получение активности аккаунта
        
        Args:
            username: Username аккаунта
            activity_type: Фильтр по типу активности
            limit: Максимальное количество записей
            
        Returns:
            List[Dict[str, Any]]: Список активности
        """
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.row_factory = sqlite3.Row
                cursor = conn.cursor()
                
                query = '''
                    SELECT aa.* FROM account_activity aa
                    JOIN accounts a ON aa.account_id = a.id
                    WHERE a.username = ?
                '''
                params = [username]
                
                if activity_type:
                    query += ' AND aa.activity_type = ?'
                    params.append(activity_type)
                    
                query += ' ORDER BY aa.timestamp DESC LIMIT ?'
                params.append(limit)
                
                cursor.execute(query, params)
                
                activities = []
                for row in cursor.fetchall():
                    activity = dict(row)
                    if activity['metadata']:
                        try:
                            activity['metadata'] = json.loads(activity['metadata'])
                        except:
                            activity['metadata'] = {}
                    else:
                        activity['metadata'] = {}
                        
                    activities.append(activity)
                    
                return activities
                
        except Exception as e:
            logger.error(f"Ошибка получения активности для {username}: {e}")
            return []
            
    def search_accounts(self, query: str, field: str = 'username') -> List[Dict[str, Any]]:
        """
        Поиск аккаунтов
        
        Args:
            query: Поисковый запрос
            field: Поле для поиска (username, email, first_name, last_name)
            
        Returns:
            List[Dict[str, Any]]: Найденные аккаунты
        """
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.row_factory = sqlite3.Row
                cursor = conn.cursor()
                
                allowed_fields = ['username', 'email', 'first_name', 'last_name', 'bio']
                if field not in allowed_fields:
                    field = 'username'
                    
                cursor.execute(
                    f'SELECT * FROM accounts WHERE {field} LIKE ? ORDER BY created_at DESC',
                    (f'%{query}%',)
                )
                
                accounts = []
                for row in cursor.fetchall():
                    account = dict(row)
                    if account['metadata']:
                        try:
                            account['metadata'] = json.loads(account['metadata'])
                        except:
                            account['metadata'] = {}
                    else:
                        account['metadata'] = {}
                        
                    accounts.append(account)
                    
                return accounts
                
        except Exception as e:
            logger.error(f"Ошибка поиска аккаунтов: {e}")
            return []
            
    def get_statistics(self) -> Dict[str, Any]:
        """
        Получение статистики аккаунтов
        
        Returns:
            Dict[str, Any]: Статистика
        """
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                stats = {}
                
                # Общее количество аккаунтов
                cursor.execute('SELECT COUNT(*) FROM accounts')
                stats['total_accounts'] = cursor.fetchone()[0]
                
                # Аккаунты по статусам
                cursor.execute('''
                    SELECT status, COUNT(*) FROM accounts 
                    GROUP BY status
                ''')
                stats['by_status'] = dict(cursor.fetchall())
                
                # Аккаунты за последние дни
                cursor.execute('''
                    SELECT DATE(created_at) as date, COUNT(*) 
                    FROM accounts 
                    WHERE created_at >= datetime('now', '-7 days')
                    GROUP BY DATE(created_at)
                    ORDER BY date
                ''')
                stats['last_7_days'] = dict(cursor.fetchall())
                
                # Общее количество постов
                cursor.execute('SELECT COUNT(*) FROM posts')
                stats['total_posts'] = cursor.fetchone()[0]
                
                # Активность за последние дни
                cursor.execute('''
                    SELECT DATE(timestamp) as date, COUNT(*) 
                    FROM account_activity 
                    WHERE timestamp >= datetime('now', '-7 days')
                    GROUP BY DATE(timestamp)
                    ORDER BY date
                ''')
                stats['activity_last_7_days'] = dict(cursor.fetchall())
                
                # Топ активности по типам
                cursor.execute('''
                    SELECT activity_type, COUNT(*) 
                    FROM account_activity 
                    GROUP BY activity_type 
                    ORDER BY COUNT(*) DESC
                    LIMIT 10
                ''')
                stats['top_activities'] = dict(cursor.fetchall())
                
                return stats
                
        except Exception as e:
            logger.error(f"Ошибка получения статистики: {e}")
            return {}
            
    def cleanup_old_activity(self, days: int = 30) -> bool:
        """
        Очистка старой активности
        
        Args:
            days: Количество дней для хранения активности
            
        Returns:
            bool: True если очистка успешна
        """
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                cursor.execute('''
                    DELETE FROM account_activity 
                    WHERE timestamp < datetime('now', '-{} days')
                '''.format(days))
                
                deleted_count = cursor.rowcount
                conn.commit()
                
                logger.info(f"Удалено {deleted_count} записей активности старше {days} дней")
                return True
                
        except Exception as e:
            logger.error(f"Ошибка очистки активности: {e}")
            return False
            
    def export_accounts(self, file_path: str, include_passwords: bool = False) -> bool:
        """
        Экспорт аккаунтов в JSON файл
        
        Args:
            file_path: Путь к файлу для экспорта
            include_passwords: Включать ли пароли в экспорт
            
        Returns:
            bool: True если экспорт успешен
        """
        try:
            accounts = self.get_all_accounts()
            
            # Фильтрация чувствительных данных
            if not include_passwords:
                for account in accounts:
                    account.pop('password', None)
                    account.pop('email_password', None)
                    
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(accounts, f, ensure_ascii=False, indent=2, default=str)
                
            logger.info(f"Аккаунты экспортированы в {file_path}")
            return True
            
        except Exception as e:
            logger.error(f"Ошибка экспорта аккаунтов: {e}")
            return False
            
    def backup_database(self, backup_path: str) -> bool:
        """
        Создание резервной копии базы данных
        
        Args:
            backup_path: Путь для резервной копии
            
        Returns:
            bool: True если резервное копирование успешно
        """
        try:
            import shutil
            shutil.copy2(self.db_path, backup_path)
            logger.info(f"Резервная копия базы данных создана: {backup_path}")
            return True
            
        except Exception as e:
            logger.error(f"Ошибка создания резервной копии: {e}")
            return False