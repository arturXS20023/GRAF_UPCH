[README_RU.md](https://github.com/user-attachments/files/36614516/README_RU.md)
# ГРАФ: УПЧ — пакет для публикации

Это серверное веб-приложение на Flask + PostgreSQL. В отличие от локального HTML-прототипа, оно поддерживает общую базу данных и вход нескольких пользователей.

## Что реализовано
- Роли `admin` и `staff`.
- Администратор подтверждает/удаляет записи; редактирует любые записи.
- Сотрудник создаёт заявки, которые появляются в общем графике только после подтверждения.
- Сотрудник не может менять чужие заявки; собственную заявку может изменить, пока она ожидает подтверждения.
- Основные съёмки зелёные; записи «Для информации» синие и выводятся после съёмок.
- Раскрывающиеся подробности, задачи, участники, автомобиль, водитель, адрес-ссылка на Яндекс Карты, ответственный.
- Справочник сотрудников и смена пароля.

## Публикация через Render
1. Создайте приватный GitHub-репозиторий и загрузите туда все файлы архива.
2. Создайте аккаунт Render и выберите **New → Blueprint**, подключите репозиторий и примените `render.yaml`.
3. Render создаст веб-сервис и PostgreSQL. Для переменной `INITIAL_USERS_JSON` задайте JSON-массив первых 10 аккаунтов (пример ниже). Это секретная переменная — не храните её в открытом репозитории.
4. После первого запуска проверьте вход, смените все начальные пароли и удалите/очистите переменную `INITIAL_USERS_JSON` в настройках сервиса.
5. Подключите собственный домен в Render и настройте DNS по подсказкам Render.

Пример `INITIAL_USERS_JSON` (замените пароли на собственные случайные секреты до первого запуска):
```json
[
  {"username":"admin1","password":"REPLACE_WITH_LONG_RANDOM_PASSWORD_1","role":"admin","full_name":"Администратор 1"},
  {"username":"admin2","password":"REPLACE_WITH_LONG_RANDOM_PASSWORD_2","role":"admin","full_name":"Администратор 2"},
  {"username":"admin3","password":"REPLACE_WITH_LONG_RANDOM_PASSWORD_3","role":"admin","full_name":"Администратор 3"},
  {"username":"admin4","password":"REPLACE_WITH_LONG_RANDOM_PASSWORD_4","role":"admin","full_name":"Администратор 4"},
  {"username":"admin5","password":"REPLACE_WITH_LONG_RANDOM_PASSWORD_5","role":"admin","full_name":"Администратор 5"},
  {"username":"staff1","password":"REPLACE_WITH_LONG_RANDOM_PASSWORD_6","role":"staff","full_name":"Сотрудник 1"},
  {"username":"staff2","password":"REPLACE_WITH_LONG_RANDOM_PASSWORD_7","role":"staff","full_name":"Сотрудник 2"},
  {"username":"staff3","password":"REPLACE_WITH_LONG_RANDOM_PASSWORD_8","role":"staff","full_name":"Сотрудник 3"},
  {"username":"staff4","password":"REPLACE_WITH_LONG_RANDOM_PASSWORD_9","role":"staff","full_name":"Сотрудник 4"},
  {"username":"staff5","password":"REPLACE_WITH_LONG_RANDOM_PASSWORD_10","role":"staff","full_name":"Сотрудник 5"}
]
```

## Локальный запуск для проверки
```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\\Scripts\\activate
pip install -r requirements.txt
export SECRET_KEY="$(python -c 'import secrets; print(secrets.token_hex(32))')"
export INITIAL_USERS_JSON='[{"username":"admin1","password":"CHANGE_THIS_TO_A_LONG_PASSWORD","role":"admin"}]'
python app.py
```
Откройте `http://localhost:5000`.

## Важные замечания перед рабочим использованием
- Не публикуйте персональные телефоны и Telegram без внутреннего согласования и проверки прав доступа.
- Не используйте демонстрационные/простые пароли. Храните `SECRET_KEY` и `INITIAL_USERS_JSON` только в секретах хостинга.
- Настройте резервное копирование PostgreSQL и ограничьте доступ к панели Render.
- В текущей первой версии список сотрудников виден всем вошедшим пользователям; редактирование и добавление — только администраторам.
- Доступ к персональным контактам сейчас доступен всем авторизованным пользователям в разделе сотрудников. Если требуется ограничить контакты отдельной ролью, это нужно изменить до запуска.
- Для полноценной эксплуатации госорганом требуется согласовать размещение, политику хранения/обработки персональных данных, аудит действий, резервное копирование и требования ИБ с ответственными специалистами.
