#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Простой скрипт запуска Instagram Bot для тестирования
Запуск без GUI для отладки и тестирования основных функций
"""

import sys
import os
import logging
import argparse
from pathlib import Path

# Добавляем путь к модулям
sys.path.append(str(Path(__file__).parent))

from core.instagram_bot import InstagramBot
from core.config_manager import ConfigManager
from core.account_manager import AccountManager
from core.data_generator import DataGenerator

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout)
    ]
)

logger = logging.getLogger(__name__)

def test_device_connection():
    """Тестирование подключения к устройству"""
    print("🔌 Тестирование подключения к устройству...")
    
    try:
        bot = InstagramBot(use_vpn=False, clear_data=False)
        
        if bot.connect_device():
            print("✅ Устройство подключено успешно!")
            print(f"📱 ID устройства: {bot.adb.device_id}")
            print(f"📐 Размер экрана: {bot.adb.screen_size}")
            return True
        else:
            print("❌ Не удалось подключиться к устройству")
            return False
            
    except Exception as e:
        print(f"❌ Ошибка подключения: {e}")
        return False

def test_vpn_connection():
    """Тестирование VPN подключения"""
    print("\n🌐 Тестирование VPN подключения...")
    
    try:
        from core.vpn_manager import VPNManager, VPNProvider
        
        vpn = VPNManager(VPNProvider.NORDVPN)
        
        # Получение текущей локации
        current_location = vpn.get_current_location()
        if current_location:
            print(f"📍 Текущий IP: {current_location.ip}")
            print(f"🌍 Локация: {current_location.country}, {current_location.city}")
            
        # Попытка смены локации
        print("🔄 Попытка смены VPN локации...")
        if vpn.change_location():
            print("✅ VPN локация изменена успешно!")
            
            # Проверка новой локации
            new_location = vpn.get_current_location()
            if new_location:
                print(f"📍 Новый IP: {new_location.ip}")
                print(f"🌍 Новая локация: {new_location.country}, {new_location.city}")
        else:
            print("⚠️ Не удалось сменить VPN локацию (возможно VPN не настроен)")
            
        return True
        
    except Exception as e:
        print(f"❌ Ошибка VPN: {e}")
        return False

def test_email_api():
    """Тестирование Email API"""
    print("\n📧 Тестирование Email API...")
    
    try:
        from core.email_api import EmailAPIManager, EmailProvider
        
        email_manager = EmailAPIManager(EmailProvider.TEMP_MAIL)
        
        # Создание временного email
        print("📩 Создание временного email...")
        email_account = email_manager.create_email_account()
        
        if email_account:
            print(f"✅ Email создан: {email_account.email}")
            print(f"🔧 Провайдер: {email_account.provider.value}")
            
            # Проверка сообщений
            print("📬 Проверка сообщений...")
            messages = email_manager.get_messages(email_account, 1)
            print(f"📨 Найдено сообщений: {len(messages)}")
            
            # Удаление аккаунта
            email_manager.delete_account(email_account)
            print("🗑️ Временный email удален")
            
            return True
        else:
            print("❌ Не удалось создать временный email")
            return False
            
    except Exception as e:
        print(f"❌ Ошибка Email API: {e}")
        return False

def test_data_generation():
    """Тестирование генерации данных"""
    print("\n🎲 Тестирование генерации данных...")
    
    try:
        generator = DataGenerator()
        
        # Генерация профиля
        print("👤 Генерация профиля пользователя...")
        profile = generator.generate_profile()
        
        print(f"📝 Имя: {profile.first_name} {profile.last_name}")
        print(f"👤 Username: {profile.username}")
        print(f"🔐 Пароль: {profile.password}")
        print(f"📧 Email: {profile.email}")
        print(f"🎂 Дата рождения: {profile.birth_date}")
        print(f"📄 Био: {profile.bio}")
        
        # Генерация нескольких профилей
        print("\n👥 Генерация 3 профилей...")
        profiles = generator.generate_multiple_profiles(3)
        
        for i, prof in enumerate(profiles, 1):
            print(f"{i}. {prof.username} ({prof.first_name} {prof.last_name})")
            
        print("✅ Генерация данных работает корректно!")
        return True
        
    except Exception as e:
        print(f"❌ Ошибка генерации данных: {e}")
        return False

def test_account_manager():
    """Тестирование менеджера аккаунтов"""
    print("\n💾 Тестирование менеджера аккаунтов...")
    
    try:
        account_manager = AccountManager()
        
        # Создание тестового аккаунта
        test_account = {
            'username': f'test_user_{int(time.time())}',
            'password': 'test_password_123',
            'email': 'test@example.com',
            'first_name': 'Test',
            'last_name': 'User',
            'bio': 'Test bio for testing 🧪',
            'status': 'active'
        }
        
        # Сохранение аккаунта
        print("💾 Сохранение тестового аккаунта...")
        if account_manager.save_account(test_account):
            print("✅ Аккаунт сохранен успешно!")
            
            # Получение аккаунта
            retrieved = account_manager.get_account(test_account['username'])
            if retrieved:
                print(f"📖 Аккаунт загружен: {retrieved['username']}")
                
                # Логирование активности
                account_manager.log_activity(
                    test_account['username'], 'test', 'Тестовая активность', True
                )
                print("📝 Активность залогирована")
                
                # Получение статистики
                stats = account_manager.get_statistics()
                print(f"📊 Всего аккаунтов в БД: {stats.get('total_accounts', 0)}")
                
                # Удаление тестового аккаунта
                account_manager.delete_account(test_account['username'])
                print("🗑️ Тестовый аккаунт удален")
                
                return True
            else:
                print("❌ Не удалось загрузить сохраненный аккаунт")
                return False
        else:
            print("❌ Не удалось сохранить аккаунт")
            return False
            
    except Exception as e:
        print(f"❌ Ошибка менеджера аккаунтов: {e}")
        return False

def register_single_account():
    """Регистрация одного тестового аккаунта"""
    print("\n🚀 Регистрация тестового аккаунта Instagram...")
    
    try:
        # Создание бота
        bot = InstagramBot(
            use_vpn=False,  # Отключаем VPN для тестирования
            clear_data=True
        )
        
        # Установка callback для прогресса
        def progress_callback(message):
            print(f"📋 {message}")
            
        bot.set_progress_callback(progress_callback)
        
        # Регистрация аккаунта
        result = bot.register_account(upload_content=False)  # Без загрузки контента
        
        if result['success']:
            account = result['account']
            print(f"✅ Аккаунт успешно зарегистрирован!")
            print(f"👤 Username: {account['username']}")
            print(f"📧 Email: {account['email']}")
            print(f"🌍 IP: {account.get('registration_ip', 'Unknown')}")
            print(f"📍 Локация: {account.get('vpn_location', 'Unknown')}")
            
            return True
        else:
            print(f"❌ Ошибка регистрации: {result['error']}")
            return False
            
    except Exception as e:
        print(f"❌ Критическая ошибка: {e}")
        return False

def run_full_test():
    """Запуск полного тестирования всех компонентов"""
    print("🧪 Запуск полного тестирования Instagram Bot...")
    print("=" * 50)
    
    tests = [
        ("Подключение к устройству", test_device_connection),
        ("VPN подключение", test_vpn_connection),
        ("Email API", test_email_api),
        ("Генерация данных", test_data_generation),
        ("Менеджер аккаунтов", test_account_manager),
    ]
    
    passed = 0
    failed = 0
    
    for test_name, test_func in tests:
        print(f"\n🔍 {test_name}...")
        try:
            if test_func():
                print(f"✅ {test_name} - ПРОЙДЕН")
                passed += 1
            else:
                print(f"❌ {test_name} - ПРОВАЛЕН")
                failed += 1
        except Exception as e:
            print(f"❌ {test_name} - ОШИБКА: {e}")
            failed += 1
            
    print("\n" + "=" * 50)
    print(f"📊 Результаты тестирования:")
    print(f"✅ Пройдено: {passed}")
    print(f"❌ Провалено: {failed}")
    print(f"📈 Успешность: {passed/(passed+failed)*100:.1f}%")
    
    if failed == 0:
        print("\n🎉 Все тесты пройдены успешно! Система готова к работе.")
    else:
        print(f"\n⚠️ Обнаружены проблемы в {failed} компонентах. Проверьте настройки.")

def main():
    """Главная функция"""
    parser = argparse.ArgumentParser(description='Instagram Bot - Тестирование и запуск')
    parser.add_argument('--test', action='store_true', help='Запуск тестов')
    parser.add_argument('--device', action='store_true', help='Тест подключения к устройству')
    parser.add_argument('--vpn', action='store_true', help='Тест VPN')
    parser.add_argument('--email', action='store_true', help='Тест Email API')
    parser.add_argument('--data', action='store_true', help='Тест генерации данных')
    parser.add_argument('--db', action='store_true', help='Тест базы данных')
    parser.add_argument('--register', action='store_true', help='Регистрация тестового аккаунта')
    parser.add_argument('--gui', action='store_true', help='Запуск GUI')
    
    args = parser.parse_args()
    
    if args.test:
        run_full_test()
    elif args.device:
        test_device_connection()
    elif args.vpn:
        test_vpn_connection()
    elif args.email:
        test_email_api()
    elif args.data:
        test_data_generation()
    elif args.db:
        test_account_manager()
    elif args.register:
        register_single_account()
    elif args.gui:
        print("🖥️ Запуск GUI...")
        try:
            import main
            main.main()
        except ImportError:
            print("❌ GUI модуль не найден. Запустите: python main.py")
    else:
        print("Instagram Auto-Registrator & Content Uploader")
        print("=" * 45)
        print()
        print("Доступные команды:")
        print("  --test      Полное тестирование всех компонентов")
        print("  --device    Тест подключения к Android устройству")
        print("  --vpn       Тест VPN подключения")
        print("  --email     Тест Email API")
        print("  --data      Тест генерации данных")
        print("  --db        Тест базы данных аккаунтов")
        print("  --register  Регистрация тестового аккаунта")
        print("  --gui       Запуск графического интерфейса")
        print()
        print("Примеры использования:")
        print("  python run.py --test           # Полное тестирование")
        print("  python run.py --device         # Проверка устройства")
        print("  python run.py --register       # Тестовая регистрация")
        print("  python run.py --gui            # Запуск GUI")
        print()
        print("Для запуска GUI используйте: python main.py")

if __name__ == '__main__':
    import time
    main()