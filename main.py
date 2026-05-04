import os
import random
import time
from datetime import datetime

import cv2
import numpy as np
import pyautogui
import pygetwindow as gw
import keyboard
import mss
from PIL import Image


class WoWFishingBot:
    def __init__(self):
        # Настройки
        self.grab_region = (860, 550, 1060, 700)   # Область поиска поплавка (x, y, w, h)
        self.template = None                # Шаблон поплавка
        self.template_path = "bobber.png"   # Файл с шаблоном
        self.cast_key = '1'                # Кнопка заброса
        self.lure_key = '2'                # Кнопка наживки (опционально)
        self.lure_timer = 0                # Таймер для наживки
        self.lure_interval = 600            # Интервал применения наживки (в секундах)
        self.fight = False                  # Режим боя (переключение по F8)
        self.double_check = True           # Двойная проверка перед кликом
        self.catching_wait = 1.4            # Время ожидания исчезновения поплавка после клика
        self.action_delay = (0.5, 1.5)      # Диапазон случайной задержки после клика

    def load_template(self):
        """Загрузка или создание шаблона поплавка"""
        if not os.path.exists(self.template_path):
            self.capture_template()
        self.template = cv2.imread(self.template_path, cv2.IMREAD_GRAYSCALE)
        if self.template is None:
            raise Exception("Не удалось загрузить шаблон поплавка")

    def capture_template(self):
        """Ассистент для создания шаблона"""
        print("\n=== СОЗДАНИЕ ШАБЛОНА ПОПЛАВКА ===")
        print("1. Зайдите в игру и закиньте удочку")
        print("2. Наведите курсор на поплавок")
        print("3. Нажмите 'T' для создания шаблона")
        print("===================================")

        while True:
            if keyboard.is_pressed('t'):
                # Делаем скриншот под курсором
                x, y = pyautogui.position()
                region_size = 40
                # Делаем скриншот
                with mss.mss() as sct:
                    monitor = {
                        "top": y - region_size//2,
                        "left": x - region_size//2,
                        "width": region_size,
                        "height": region_size
                    }
                    img = sct.grab(monitor)
                    img = Image.frombytes("RGB", img.size, img.bgra, "raw", "BGRX")
                    img = img.convert("L")  # Переводим в градации серого
                    img.save(self.template_path)
                    print("Шаблон сохранен!")
                    break
            time.sleep(0.1)

    def find_bobber(self, screenshot):
        """Поиск поплавка на скриншоте"""
        # Переводим в градации серого
        if len(screenshot.shape) == 3:
            gray = cv2.cvtColor(screenshot, cv2.COLOR_BGR2GRAY)
        else:
            gray = screenshot

        # Поиск по шаблону
        result = cv2.matchTemplate(gray, self.template, cv2.TM_CCOEFF_NORMED)
        _, max_val, _, max_loc = cv2.minMaxLoc(result)

        if max_val > 0.6:  # Порог совпадения
            return (max_loc[0] + self.grab_region[0] + self.template.shape[1] // 2,
                    max_loc[1] + self.grab_region[1] + self.template.shape[0] // 2)
        return None

    def is_bite(self, prev_screenshot, current_screenshot):
        """Определение поклевки по изменению кадра"""
        # Переводим в градации серого
        prev_gray = cv2.cvtColor(prev_screenshot, cv2.COLOR_BGR2GRAY)
        curr_gray = cv2.cvtColor(current_screenshot, cv2.COLOR_BGR2GRAY)

        # Вычисляем разницу
        diff = cv2.absdiff(prev_gray, curr_gray)
        _, thresh = cv2.threshold(diff, 25, 255, cv2.THRESH_BINARY)

        # Подсчитываем измененные пиксели
        non_zero_count = cv2.countNonZero(thresh)
        total_pixels = thresh.shape[0] * thresh.shape[1]
        change_percentage = (non_zero_count / total_pixels) * 100

        return change_percentage > 10  # Порог срабатывания

    def cast(self):
        """Заброс удочки"""
        pyautogui.press(self.cast_key)
        # Случайная задержка
        time.sleep(random.uniform(0.1, 0.3))

    def click_bobber(self, x, y):
        """Клик по поплавку"""
        pyautogui.moveTo(x, y, duration=random.uniform(0.1, 0.3))
        pyautogui.rightClick()
        time.sleep(self.catching_wait)

    def use_lure(self):
        """Использование наживки"""
        pyautogui.press(self.lure_key)
        # Сбрасываем таймер
        self.lure_timer = time.time()

    def random_delay(self):
        """Случайная задержка между действиями"""
        delay = random.uniform(self.action_delay[0], self.action_delay[1])
        time.sleep(delay)

    def toggle_fight(self):
        """Переключение режима боя"""
        self.fight = not self.fight
        status = "ВКЛЮЧЕН" if self.fight else "ВЫКЛЮЧЕН"
        print(f"Режим боя {status}!")

    def use_fight_mode(self):
        """Действия в режиме боя"""
        # Нажимаем на пробел для прыжков
        pyautogui.press('space')
        time.sleep(random.uniform(0.1, 0.3))
        # Иногда нажимаем клавиши атаки
        if random.random() < 0.3:
            pyautogui.press('1')
            time.sleep(random.uniform(0.1, 0.2))

    def run(self):
        """Основной цикл работы бота"""
        print("\n=== WoW Fishing Bot ===")
        print(f"  - Клавиша заброса: {self.cast_key}")
        print(f"  - Остановка: ESC")
        print(f"  - Создать шаблон поплавка: T")
        print(f"  - Режим боя (F8): {'ВКЛЮЧЕН' if self.fight else 'ВЫКЛЮЧЕН'}")
        print("===================================")

        # Загружаем шаблон
        self.load_template()
        print("Шаблон поплавка загружен!")

        # Инициализируем снятие скриншотов
        screenshot = None
        attempt_count = 0
        self.lure_timer = time.time()

        while True:
            try:
                # Проверка нажатия клавиш управления
                if keyboard.is_pressed('escape'):
                    print("\nБот остановлен пользователем")
                    break
                if keyboard.is_pressed('t'):
                    self.capture_template()
                    self.load_template()
                    continue
                if keyboard.is_pressed('f8'):
                    self.toggle_fight()
                    time.sleep(0.5)  # Задержка, чтобы избежать множественных переключений
                    continue

                # Режим боя
                if self.fight:
                    self.use_fight_mode()
                    self.random_delay()
                    continue

                # Режим рыбалки
                # Забрасываем удочку
                if attempt_count == 0:
                    self.cast()
                    # Ждем пока поплавок появится
                    time.sleep(3)
                    # Делаем первый скриншот
                    with mss.mss() as sct:
                        monitor = {
                            "top": self.grab_region[1],
                            "left": self.grab_region[0],
                            "width": self.grab_region[2],
                            "height": self.grab_region[3]
                        }
                        img = sct.grab(monitor)
                        screenshot = np.array(img)
                        screenshot = cv2.cvtColor(screenshot, cv2.COLOR_BGRA2BGR)
                    attempt_count += 1
                    continue

                # Делаем новый скриншот
                with mss.mss() as sct:
                    monitor = {
                        "top": self.grab_region[1],
                        "left": self.grab_region[0],
                        "width": self.grab_region[2],
                        "height": self.grab_region[3]
                    }
                    img = sct.grab(monitor)
                    current_screenshot = np.array(img)
                    current_screenshot = cv2.cvtColor(current_screenshot, cv2.COLOR_BGRA2BGR)

                # Проверка на поклевку
                if self.is_bite(screenshot, current_screenshot):
                    # Делаем двойную проверку
                    if self.double_check:
                        time.sleep(0.1)
                        with mss.mss() as sct:
                            img = sct.grab(monitor)
                            check_screenshot = np.array(img)
                            check_screenshot = cv2.cvtColor(check_screenshot, cv2.COLOR_BGRA2BGR)
                        if not self.is_bite(current_screenshot, check_screenshot):
                            screenshot = current_screenshot
                            continue

                    # Находим поплавок
                    bobber_pos = self.find_bobber(current_screenshot)
                    if bobber_pos:
                        self.click_bobber(bobber_pos[0], bobber_pos[1])
                        # Сброс счетчика
                        attempt_count = 0
                        # Случайная задержка перед следующим забросом
                        self.random_delay()
                    else:
                        # Не нашли поплавок, возможно упустили рыбу
                        attempt_count = 0
                        self.random_delay()

                screenshot = current_screenshot

                # Использование наживки
                if self.lure_key and time.time() - self.lure_timer > self.lure_interval:
                    self.use_lure()
                    print("Наживка применена!")

                # Небольшая задержка между проверками
                time.sleep(random.uniform(0.2, 0.5))

            except Exception as e:
                print(f"Ошибка: {e}")
                time.sleep(1)

def main():
    bot = WoWFishingBot()
    bot.run()

if __name__ == "__main__":
    main()