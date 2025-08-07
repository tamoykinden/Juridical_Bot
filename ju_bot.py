import telebot
from telebot import types
import re
import requests
import os
from fuzzywuzzy import process, fuzz
import pymorphy2
import configparser
from config import CASES, BUTTON_NAMES, TEMPLATES, CATEGORIES, CATEGORY_NAME

# Чтение конфигурации
configparser = configparser.ConfigParser()
configparser.read("settings.ini")

# Конфиденциальные данные
Token = configparser["Conf_Data"]["Token"]
Chat_ID = configparser["Conf_Data"]["Chat_ID"]

# Проверка, что chat_id был успешно получен
if Chat_ID is None:
    print("Программа завершает работу, так как не удалось получить Chat ID.")
    exit()

bot = telebot.TeleBot(Token)

# Инициализация pymorphy2 для лемматизации
morph = pymorphy2.MorphAnalyzer()

# Обработчик команды /start
@bot.message_handler(commands=['start'])
def send_welcome(message):
    markup = types.ReplyKeyboardMarkup(row_width=2)
    itembtn1 = types.KeyboardButton('Список кейсов 📄')
    itembtn2 = types.KeyboardButton('Поиск кейса 🔎')
    itembtn3 = types.KeyboardButton('Поиск по категориям 🗃️')
    itembtn4 = types.KeyboardButton('Обратная связь ❤️')
    markup.add(itembtn1, itembtn2, itembtn3, itembtn4)

    # Приветственное сообщение с инструкцией
    bot.send_message(message.chat.id,
                     "Привет! Я твой юридический бот помощник. Чтобы начать, выберите одну из опций ниже или введи команду /help, чтобы узнать больше. В следующий раз можно просто написать мне 'привет'",
                     reply_markup=markup)

# Обработчик команды /help
@bot.message_handler(commands=['help'])
def send_help(message):
    bot.send_message(message.chat.id,
                     "Вот что я могу:\n\n"
                     "1. **Список кейсов** - Показать все доступные кейсы.\n"
                     "2. **Поиск кейса** - Найти кейс по ключевым словам.\n"
                     "3. **Поиск по категориям** - Найти кейсы по категориям.\n"
                     "4. **Обратная связь** - Отправить отзыв или запрос на поддержку.\n\n"
                     "Чтобы начать, выбери одну из опций ниже или введи команду /start.")

# Обработчик текстовых сообщений для приветствий и запроса помощи
@bot.message_handler(func=lambda message: re.match(r'\b(привет|хай|салют|помоги)\b', message.text, re.IGNORECASE))
def send_welcome(message):
    markup = types.ReplyKeyboardMarkup(row_width=2)
    itembtn1 = types.KeyboardButton('Список кейсов 📄')
    itembtn2 = types.KeyboardButton('Поиск кейса 🔎')
    itembtn3 = types.KeyboardButton('Поиск по категориям 🗃️')
    itembtn4 = types.KeyboardButton('Обратная связь ❤️')
    markup.add(itembtn1, itembtn2, itembtn3, itembtn4)
    bot.send_message(message.chat.id, "Привет! Что вы хотите сделать?", reply_markup=markup)

# Обработчик кнопок
@bot.message_handler(func=lambda message: message.text == 'Список кейсов 📄')
def send_cases_list(message):
    markup = types.InlineKeyboardMarkup(row_width=2)
    for key in CASES.keys():
        markup.add(types.InlineKeyboardButton(BUTTON_NAMES[key], callback_data=key))
    bot.send_message(message.chat.id, "Выберите кейс:", reply_markup=markup)

# Обработчик для поиска кейсов через обычные сообщения
@bot.message_handler(func=lambda message: message.text == 'Поиск кейса 🔎')
def send_search_prompt(message):
    msg = bot.send_message(message.chat.id, "Введите ключевые слова для поиска кейса (через запятую):")
    bot.register_next_step_handler(msg, process_search_step)

def process_search_step(message):
    keywords = [kw.strip().lower() for kw in message.text.split(',')]
    lemmatized_keywords = [morph.parse(kw)[0].normal_form for kw in keywords]
    found_cases = {}

    for key, value in CASES.items():
        # Преобразуем текст кейса в нижний регистр и лемматизируем его
        case_text = value.lower()
        lemmatized_case_text = ' '.join([morph.parse(word)[0].normal_form for word in case_text.split()])

        # Преобразуем название кейса в нижний регистр и лемматизируем его
        case_name = BUTTON_NAMES[key].lower()
        lemmatized_case_name = ' '.join([morph.parse(word)[0].normal_form for word in case_name.split()])

        # Проверяем, содержит ли текст кейса или его название все ключевые слова с некоторой степенью сходства
        if all(process.extractOne(kw, [lemmatized_case_text, lemmatized_case_name], scorer=fuzz.partial_ratio)[1] > 85 for kw in lemmatized_keywords):
            found_cases[key] = value

    if found_cases:
        markup = types.InlineKeyboardMarkup(row_width=2)
        for key, value in found_cases.items():
            markup.add(types.InlineKeyboardButton(BUTTON_NAMES[key], callback_data=key))
        bot.send_message(message.chat.id, "Найденные кейсы:", reply_markup=markup)
    else:
        bot.send_message(message.chat.id, "Кейсы по вашему запросу не найдены.")

# Обработчик кнопки "Поиск по категориям"
@bot.message_handler(func=lambda message: message.text == 'Поиск по категориям 🗃️')
def send_categories(message):
    markup = types.InlineKeyboardMarkup(row_width=2)
    for key in CATEGORIES.keys():
        markup.add(types.InlineKeyboardButton(CATEGORY_NAME[key], callback_data=f'cat_{key}'))
    bot.send_message(message.chat.id, "Выберите категорию:", reply_markup=markup)

# Обработчик callback-запросов для категорий
@bot.callback_query_handler(func=lambda call: call.data.startswith('cat_'))
def callback_query_category(call):
    category_id = call.data.split('_')[1]
    if category_id in CATEGORIES:
        case_ids = CATEGORIES[category_id]
        markup = types.InlineKeyboardMarkup(row_width=2)
        for case_id in case_ids:
            markup.add(types.InlineKeyboardButton(BUTTON_NAMES[case_id], callback_data=case_id))
        bot.send_message(call.message.chat.id, f"Кейсы в категории '{CATEGORY_NAME[category_id]}':", reply_markup=markup)

# Обработчик callback-запросов для кейсов
@bot.callback_query_handler(func=lambda call: call.data in CASES)
def callback_query_case(call):
    case_id = call.data
    if case_id in CASES:
        # Отправка текстового сообщения с решением кейса
        bot.send_message(call.message.chat.id, CASES[case_id])

        # Отправка файлов с шаблонами претензии, если они доступны
        if case_id in TEMPLATES:
            for file_path in TEMPLATES[case_id]:
                if os.path.exists(file_path):
                    with open(file_path, 'rb') as file:
                        bot.send_document(call.message.chat.id, file)
                else:
                    bot.send_message(call.message.chat.id, f"Файл с шаблоном претензии не найден: {file_path}")

# Обработчик для получения обратной связи
@bot.message_handler(func=lambda message: message.text == 'Обратная связь ❤️')
def send_feedback_prompt(message):
    # Скрываем клавиатуру с кнопками
    markup = types.ReplyKeyboardRemove()
    msg = bot.send_message(message.chat.id, "Пожалуйста, оставьте ваш отзыв или опишите Вашу ситуацию, которой нет в списке. Мы обязательно добавим и решим Ваш случай.:", reply_markup=markup)
    bot.register_next_step_handler(msg, process_feedback_step)

def process_feedback_step(message):
    feedback = message.text
    user_id = message.from_user.id
    user_name = message.from_user.first_name
    feedback_message = f"Отзыв от пользователя {user_name} (ID: {user_id}):\n\n{feedback}"

    # Отправка обратной связи в указанный чат или канал
    bot.send_message(Chat_ID, feedback_message)

    bot.send_message(message.chat.id, "Спасибо за ваш отзыв! Мы ценим ваше мнение.")

    # Возвращаем клавиатуру с кнопками
    markup = types.ReplyKeyboardMarkup(row_width=2)
    itembtn1 = types.KeyboardButton('Список кейсов 📄')
    itembtn2 = types.KeyboardButton('Поиск кейса 🔎')
    itembtn3 = types.KeyboardButton('Поиск по категориям 🗃️')
    itembtn4 = types.KeyboardButton('Обратная связь ❤️')
    markup.add(itembtn1, itembtn2, itembtn3, itembtn4)
    bot.send_message(message.chat.id, "Что вы хотите сделать дальше?", reply_markup=markup)

# Запуск бота
bot.polling()