"""
Поиск слов — Kivy GUI приложение с двумя режимами:
  1) По шаблону  — вводишь слово с пропусками (_), находит слова той же длины,
                    совпадающие по известным буквам.
  2) Анаграмма    — вводишь буквы в любом порядке, находит все слова,
                    которые можно составить именно из этих букв.

Файл словаря words_alpha.txt должен лежать в той же папке, что и этот
скрипт (или рядом с итоговым .apk после сборки через Buildozer — тогда
его нужно указать в buildozer.spec в source.include_exts и положить
в корень проекта).

Установка:  pip install kivy
Запуск:     python word_finder_kivy.py
"""

from fnmatch import fnmatch
from collections import Counter
import os

from kivy.app import App
from kivy.core.window import Window
from kivy.lang import Builder
from kivy.properties import StringProperty, ListProperty
from kivy.uix.screenmanager import Screen
from kivy.metrics import dp
from kivy.animation import Animation
from kivy.factory import Factory
from kivy.clock import Clock

# ------------------------------------------------------------------
# Цветовая палитра (тёмная, современная тема)
# ------------------------------------------------------------------
BG_COLOR = (0.06, 0.08, 0.12, 1)
CARD_COLOR = (0.10, 0.13, 0.18, 1)
ACCENT = (0.98, 0.70, 0.25, 1)
TEXT_COLOR = (0.92, 0.93, 0.95, 1)
MUTED_COLOR = (0.55, 0.60, 0.68, 1)
ERROR_COLOR = (0.92, 0.35, 0.35, 1)
TAB_INACTIVE = (0.16, 0.19, 0.25, 1)

# Словарь лежит рядом со скриптом (и, соответственно, рядом с apk)
WORDS_FILE_NAME = "words_alpha.txt"
WORDS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), WORDS_FILE_NAME)

Window.clearcolor = BG_COLOR

KV = """
#:import dp kivy.metrics.dp

<RoundButton@ButtonBehavior+BoxLayout>:
    bg_color: (0.98, 0.70, 0.25, 1)
    text: ""
    text_color: (0.06, 0.08, 0.12, 1)
    canvas.before:
        Color:
            rgba: self.bg_color
        RoundedRectangle:
            pos: self.pos
            size: self.size
            radius: [dp(14)]
    Label:
        text: root.text
        color: root.text_color
        bold: True
        font_size: '16sp'

<TabButton@ButtonBehavior+BoxLayout>:
    bg_color: (0.16, 0.19, 0.25, 1)
    text: ""
    text_color: (0.92, 0.93, 0.95, 1)
    canvas.before:
        Color:
            rgba: self.bg_color
        RoundedRectangle:
            pos: self.pos
            size: self.size
            radius: [dp(12)]
    Label:
        text: root.text
        color: root.text_color
        bold: True
        font_size: '15sp'

<ResultChip@BoxLayout>:
    word_text: ""
    size_hint_y: None
    height: dp(40)
    canvas.before:
        Color:
            rgba: (0.10, 0.13, 0.18, 1)
        RoundedRectangle:
            pos: self.pos
            size: self.size
            radius: [dp(10)]
    Label:
        text: root.word_text
        color: (0.92, 0.93, 0.95, 1)
        font_size: '16sp'
        halign: 'left'
        valign: 'middle'
        text_size: self.size
        padding: [dp(14), 0]

<MainScreen>:
    BoxLayout:
        orientation: 'vertical'
        padding: dp(20)
        spacing: dp(14)

        canvas.before:
            Color:
                rgba: (0.06, 0.08, 0.12, 1)
            Rectangle:
                pos: self.pos
                size: self.size

        # Заголовок
        BoxLayout:
            size_hint_y: None
            height: dp(56)
            Label:
                text: "Поиск слов"
                font_size: '26sp'
                bold: True
                color: (0.92, 0.93, 0.95, 1)
                halign: 'left'
                valign: 'middle'
                text_size: self.size

        # Переключатель режимов
        BoxLayout:
            size_hint_y: None
            height: dp(46)
            spacing: dp(10)

            TabButton:
                text: "По шаблону"
                bg_color: (0.98, 0.70, 0.25, 1) if root.mode == 'pattern' else (0.16, 0.19, 0.25, 1)
                text_color: (0.06, 0.08, 0.12, 1) if root.mode == 'pattern' else (0.92, 0.93, 0.95, 1)
                on_release: root.set_mode('pattern')

            TabButton:
                text: "Анаграмма"
                bg_color: (0.98, 0.70, 0.25, 1) if root.mode == 'anagram' else (0.16, 0.19, 0.25, 1)
                text_color: (0.06, 0.08, 0.12, 1) if root.mode == 'anagram' else (0.92, 0.93, 0.95, 1)
                on_release: root.set_mode('anagram')

        # Поле ввода
        BoxLayout:
            size_hint_y: None
            height: dp(64)
            spacing: dp(10)
            canvas.before:
                Color:
                    rgba: (0.10, 0.13, 0.18, 1)
                RoundedRectangle:
                    pos: self.pos
                    size: self.size
                    radius: [dp(14)]
            TextInput:
                id: pattern_input
                multiline: False
                background_color: (0,0,0,0)
                foreground_color: (0.92, 0.93, 0.95, 1)
                cursor_color: (0.98, 0.70, 0.25, 1)
                padding: [dp(16), dp(18)]
                font_size: '20sp'
                hint_text: root.hint_text
                hint_text_color: (0.55, 0.60, 0.68, 1)
                on_text_validate: root.search()

        # Кнопки действий
        BoxLayout:
            size_hint_y: None
            height: dp(52)
            spacing: dp(12)

            RoundButton:
                text: "Искать"
                bg_color: (0.98, 0.70, 0.25, 1)
                text_color: (0.06, 0.08, 0.12, 1)
                on_release: root.search()

            RoundButton:
                text: "Очистить"
                bg_color: (0.16, 0.19, 0.25, 1)
                text_color: (0.92, 0.93, 0.95, 1)
                on_release: root.clear_all()

        # Статус
        Label:
            id: status_label
            text: root.status_text
            size_hint_y: None
            height: dp(24)
            font_size: '14sp'
            color: root.status_color
            halign: 'left'
            valign: 'middle'
            text_size: self.size

        # Список результатов
        ScrollView:
            do_scroll_x: False
            BoxLayout:
                id: results_box
                orientation: 'vertical'
                size_hint_y: None
                height: self.minimum_height
                spacing: dp(8)
                padding: [0, dp(4)]
"""


class MainScreen(Screen):
    status_text = StringProperty("Словарь ещё не загружен.")
    status_color = ListProperty(MUTED_COLOR)
    mode = StringProperty("pattern")          # 'pattern' или 'anagram'
    hint_text = StringProperty("например: h_llo или c_t")

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.words = set()
        self._load_words()

    # -----------------------------------------------------------
    def _load_words(self):
        """Загружает словарь слов из файла рядом со скриптом/apk."""
        if not os.path.exists(WORDS_PATH):
            self.status_text = f"Файл не найден: {WORDS_FILE_NAME}"
            self.status_color = ERROR_COLOR
            self.words = set()
            return
        try:
            with open(WORDS_PATH, encoding="utf-8", errors="ignore") as f:
                self.words = set(w.strip().lower() for w in f.read().splitlines() if w.strip())
            self.status_text = f"Загружено слов: {len(self.words)}"
            self.status_color = MUTED_COLOR
        except Exception as e:
            self.status_text = f"Ошибка чтения файла: {e}"
            self.status_color = ERROR_COLOR
            self.words = set()

    # -----------------------------------------------------------
    def set_mode(self, new_mode):
        self.mode = new_mode
        self.hint_text = (
            "например: h_llo или c_t" if new_mode == "pattern"
            else "например: hcaep (англ. буквы вперемешку)"
        )
        self.ids.results_box.clear_widgets()
        if self.words:
            self.status_text = f"Загружено слов: {len(self.words)}"
            self.status_color = MUTED_COLOR

    # -----------------------------------------------------------
    def search(self):
        query = self.ids.pattern_input.text.strip().lower()
        results_box = self.ids.results_box
        results_box.clear_widgets()

        if not self.words:
            self.status_text = "Словарь пуст. Проверьте наличие файла words_alpha.txt."
            self.status_color = ERROR_COLOR
            return

        if not query:
            self.status_text = "Введите текст для поиска."
            self.status_color = ERROR_COLOR
            return

        if not self._is_english_only(query):
            self.status_text = "Введите только на английском языке."
            self.status_color = ERROR_COLOR
            return

        # Сразу показываем "Ищу...", а сам поиск запускаем через мгновение,
        # чтобы Kivy успел отрисовать этот статус на экране.
        self.status_text = "Ищу..."
        self.status_color = MUTED_COLOR
        Clock.schedule_once(lambda dt: self._run_search(query), 0.05)

    @staticmethod
    def _is_english_only(text):
        """Проверяет, что все буквы в тексте — латинские (a-z), без учёта '_'."""
        for ch in text:
            if ch.isalpha() and not ('a' <= ch <= 'z'):
                return False
        return True

    def _run_search(self, query):
        if self.mode == "pattern":
            matches = self._search_pattern(query)
        else:
            matches = self._search_anagram(query)

        if matches:
            self.status_text = f"Найдено совпадений: {len(matches)}"
            self.status_color = ACCENT
            for w in matches:
                self._add_result_chip(w)
        else:
            self.status_text = "Совпадений не найдено."
            self.status_color = ERROR_COLOR

    def _search_pattern(self, pattern):
        """Поиск по шаблону: '_' — любая буква на этом месте."""
        glob_pattern = pattern.replace("_", "?")
        return sorted(
            w for w in self.words
            if len(w) == len(pattern) and fnmatch(w, glob_pattern)
        )

    def _search_anagram(self, letters):
        """Поиск анаграмм: слова, состоящие ровно из тех же букв."""
        cleaned = "".join(ch for ch in letters if ch.isalpha())
        target = Counter(cleaned)
        return sorted(w for w in self.words if Counter(w) == target)

    def _add_result_chip(self, word):
        chip = Factory.ResultChip()
        chip.word_text = word
        chip.opacity = 0
        self.ids.results_box.add_widget(chip)
        Animation(opacity=1, duration=0.18).start(chip)

    # -----------------------------------------------------------
    def clear_all(self):
        self.ids.pattern_input.text = ""
        self.ids.results_box.clear_widgets()
        self.status_text = f"Загружено слов: {len(self.words)}" if self.words else "Словарь не загружен."
        self.status_color = MUTED_COLOR


class WordFinderApp(App):
    def build(self):
        self.title = "Поиск слов"
        Builder.load_string(KV)
        return MainScreen()


if __name__ == "__main__":
    WordFinderApp().run()
