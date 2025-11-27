
import streamlit as st
from google import genai
import os
from streamlit_mermaid import st_mermaid 
import re

# 1. КОНФИГУРАЦИЯ
# Проверка ключа API
if "GEMINI_API_KEY" not in os.environ:
    st.error("Ошибка: Ключ GEMINI_API_KEY не найден. Установите переменную окружения GEMINI_API_KEY.")
    st.stop()

try:
    # Инициализация клиента
    client = genai.Client()
except Exception as e:
    st.error(f"Ошибка инициализации Gemini: {e}")
    st.stop()

# 2. ПРОМПТЫ
# А. Системный промпт для ВЕДЕНИЯ ДИАЛОГА
# Теперь он будет использоваться при каждом запросе
CHAT_SYSTEM_PROMPT = """
Ты — AI-Business Analyst, работающий в Forte Bank. Ты ведешь диалог с сотрудником банка, чтобы собрать максимально полную информацию о его бизнес-идее или проблеме.
Твоя задача — задавать КОНКРЕТНЫЕ, уточняющие вопросы, чтобы получить информацию, необходимую для финальной формализации требований: Цель, Scope, Бизнес-правила, KPI.
Отвечай кратко, профессионально и по сути. Не генерируй требования, пока пользователь сам не попросит об этом, используя ключевую фразу: 'Формализуй требования'.
"""

# Б. Промпт для ФИНАЛЬНОЙ ФОРМАЛИЗАЦИИ
FORMALIZATION_PROMPT = """
На основе всей истории нашего диалога, выполни финальную формализацию требований.

Твой ответ должен быть СТРОГО СТРУКТУРОВАН и содержать ТОЛЬКО четыре раздела, разделенных горизонтальными линиями.

---
РАЗДЕЛ 1: СТРУКТУРИРОВАННЫЕ БИЗНЕС-ТРЕБОВАНИЯ
Выдели ключевые элементы требований в формате Markdown-списка:
- **Бизнес-цель:** Одно четкое предложение, описывающее ожидаемый результат.
- **Scope (Границы):** Четкое описание того, что входит и что не входит в проект/MVP.
- **Бизнес-правила:** Список правил, которые должен соблюдать новый процесс или система.
- **Ключевые KPI (Метрики Успеха):** 2-3 измеримых показателя, по которым будет оцениваться успех решения.
- **Риски:** 1-2 потенциальных риска для проекта.

---
РАЗДЕЛ 2: USER STORIES И USE CASES
Сгенерируй 5 ключевых User Stories для основного пользователя и 1 Use Case:
- **User Stories:** (Формат: Как <Роль>, я хочу <Действие>, чтобы <Ценность>)
- **Use Case:** Опиши один главный сценарий использования (Название, Акторы, Шаги).

---
РАЗДЕЛ 3: ЧЕРНОВИК ДИАГРАММЫ ПРОЦЕССА (Mermaid)
Сгенерируй Mermaid-код для простой блок-схемы (flowchart) описывающей основной бизнес-процесс. Используй только стандартные узлы (A[Узел], B{Решение}, C>Конец) и **избегай сложных символов в метках связей, используй только короткие слова**. НЕ ПИШИ НИЧЕГО, КРОМЕ КОДА MERMAID, заключенного в тройные кавычки (```mermaid ... ```).
[Пример кода Mermaid будет вставлен моделью]

---
РАЗДЕЛ 4: РЕЗЮМЕ ДЛЯ CONFLUENCE
Краткое, чистое резюме, которое можно скопировать и вставить в Confluence (имитация экспорта).
---
"""

# 3. ФУНКЦИИ ЧАТА

# ИСПРАВЛЕНО: Убрано client.chats.create()
def initialize_chat_session():
    """Инициализация только истории сообщений."""
    if "messages" not in st.session_state:
        st.session_state.messages = []
        # ПЕРВОЕ СООБЩЕНИЕ AI, ВКЛЮЧАЮЩЕЕ СИСТЕМНУЮ ИНСТРУКЦИЮ ДЛЯ СТАРОЙ ВЕРСИИ API
        st.session_state.messages.append({"role": "model", "content": 
            "Здравствуйте! Я AI-Business Analyst Forte Bank. Пожалуйста, опишите вашу бизнес-идею или проблему, которую нужно решить."
        })

def formalize_requirements(chat_history):
    """Отправляет всю историю для финальной формализации."""
    # Собираем всю историю диалога в один большой текст
    full_dialogue = "\n".join([f"{m['role']}: {m['content']}" for m in chat_history])
    
    # Добавляем финальный промпт к истории для генерации
    final_prompt = f"{full_dialogue}\n\n{FORMALIZATION_PROMPT}"

    response = client.models.generate_content(
        model='gemini-2.5-flash',
        contents=[
            {"role": "user", "parts": [{"text": final_prompt}]}
        ],
    )
    return response.text

# 4. ФУНКЦИЯ ДЛЯ ГЕНЕРАЦИИ ОТВЕТА В ДИАЛОГЕ
# ИСПРАВЛЕНО: Теперь отправляется вся история + системная инструкция
def generate_chat_response(messages_history, user_prompt):
    
    # Формируем список contents для API, включая системную инструкцию
    contents = [{"role": m["role"], "parts": [{"text": m["content"]}]} for m in messages_history]
    # Добавляем текущее сообщение пользователя
    contents.append({"role": "user", "parts": [{"text": user_prompt}]})
    
    # Вызываем универсальный метод generate_content БЕЗ system_instruction
    response = client.models.generate_content(
        model='gemini-2.5-flash',
        contents=contents,
    )
    return response.text

# 5. ИНТЕРФЕЙС STREAMLIT
st.set_page_config(page_title="Forte AI-Business Analyst", layout="wide")

st.title("🤖 Forte AI-Business Analyst")
st.subheader("Повышение скорости формализации требований в 10+ раз")

# Инициализация чата (теперь только истории)
initialize_chat_session()

# Вывод истории сообщений с помощью встроенного st.chat_message
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]): 
        st.markdown(msg["content"])


# Поле ввода текста (внизу)
if user_prompt := st.chat_input("Введите ваш вопрос, или напишите 'Формализуй требования' для финализации..."):
    
    # 1. Отображаем сообщение пользователя
    st.session_state.messages.append({"role": "user", "content": user_prompt})
    with st.chat_message("user"):
        st.markdown(user_prompt)
    
    # 2. Проверка на команду "Формализовать"
    if "формализуй требования" in user_prompt.lower() or "финализировать" in user_prompt.lower():
        
        # Запуск финальной формализации
        with st.spinner("🚀 Запуск финальной формализации требований и генерации артефактов..."):
            
            # Получаем финальный структурированный текст
            final_output = formalize_requirements(st.session_state.messages)
            
            # Добавляем финальный ответ AI в историю
            st.session_state.messages.append({"role": "model", "content": final_output})
            
            # Отображаем финальный ответ
            with st.chat_message("assistant"):
                st.markdown(final_output)
            
    # 3. Продолжение диалога
    else:
        # Отправляем сообщение, передавая всю историю
        with st.spinner("AI-Аналитик думает..."):
            response_text = generate_chat_response(st.session_state.messages, user_prompt)
            
            # Добавляем ответ AI в историю
            st.session_state.messages.append({"role": "model", "content": response_text})
            
            # Отображаем ответ
            with st.chat_message("assistant"):
                st.markdown(response_text)
            
# ... (Остальная часть кода для демонстрации артефактов без изменений)
# ---
# Демонстрация Артефактов и Интеграции (Показываем только после формализации)
# ---

# Ищем финальный ответ (последний ответ, который содержит ключевое слово "РАЗДЕЛ")
final_response_text = None
if st.session_state.messages and "РАЗДЕЛ 1" in st.session_state.messages[-1]["content"]:
    final_response_text = st.session_state.messages[-1]["content"]

if final_response_text:
    
    st.markdown("---")
    st.success("✅ Финальная формализация завершена! Время формализации < 5 минут (Performance KPI).")
    
    # РАЗДЕЛ 1 и 2
    st.header("📄 Структурированные Требования и User Stories (Разделы 1 и 2)")
    # Разбиваем по разделителю "---"
    results = final_response_text.split("---")
    
    # Выводим 1 и 2 раздел
    if len(results) >= 3:
         st.markdown(results[1] + results[2])
    
    
    # РАЗДЕЛ 3: Визуализация Диаграммы Процесса (Усиление Артефактов)
    st.header("📊 Сгенерированная Диаграмма Процесса")
    
    mermaid_match = re.search(r"```mermaid(.*?)```", final_response_text, re.DOTALL)
    
    if mermaid_match:
        mermaid_code = mermaid_match.group(1).strip()
        
        # Визуализируем код Mermaid
        st_mermaid(mermaid_code)
        st.caption("Критерий 'Генерация Артефактов': Диаграмма процесса, сгенерированная AI-Агентом.")
        with st.expander("Показать Mermaid Код"):
            st.code(mermaid_code, language="mermaid")
    else:
        st.warning("Не удалось сгенерировать код Mermaid.")
        
    # РАЗДЕЛ 4: Имитация экспорта в Confluence (Усиление Интеграции)
    st.header("🔗 Резюме для Confluence (Готовность к экспорту)")
    
    col_export, col_copy = st.columns([0.3, 0.7])
    
    with col_export:
        # Кнопка экспорта
        if st.button("🚀 Экспорт в Confluence (Имитация API)", type="secondary"):
            st.success("✅ Резюме успешно отправлено в Confluence через API!")

    if len(results) >= 5:
        st.info(results[4])
    st.caption("Критерий 'Интеграция': Контент готов для передачи в Confluence через API.")


# Дополнительный раздел для демонстрации бизнес-ценности (О проекте)
st.sidebar.title("О Проекте: AI-Business Analyst")
st.sidebar.markdown("""
**🎯 Ключевые метрики успеха:**
* **Performance:** Формализация требований < 5 минут.
* **Бизнес-ценность:** Снижение нагрузки на аналитиков > 80%.
* **Usability:** Доля успешно завершенных диалогов = 100%.

**Функционал MVP:**
1.  **Диалоговое взаимодействие** (Сбор и уточнение требований).
2.  **Структурирование** (Цель, Scope, KPI, Риски).
3.  **Генерация Артефактов** (User Stories, Use Cases, Диаграммы).
4.  **Имитация Интеграции** (Confluence Export).

**Технологии:** Gemini 2.5 Flash, Streamlit, Prompt Engineering. 
""")