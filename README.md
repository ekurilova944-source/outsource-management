# Outsource Management System

[![Python](https://img.shields.io/badge/Python-3.10+-blue.svg)](https://www.python.org/)
[![Django](https://img.shields.io/badge/Django-4.2-green.svg)](https://www.djangoproject.com/)
[![DRF](https://img.shields.io/badge/DRF-3.14-red.svg)](https://www.django-rest-framework.org/)

> CRM-система для управления аутсорсинговой компанией: клиенты, фрилансеры, проекты, задачи, учёт времени и финансов.

[Возможности](#возможности) · [Установка](#установка) · [Технологии](#технологии) · [Скриншоты](#скриншоты)

## Возможности
- Управление клиентами и фрилансерами
- Ведение проектов и задач
- Учёт рабочего времени
- Финансовый учёт и платежи
- Дашборды и аналитика
- Разграничение прав доступа (менеджер, бухгалтер, фрилансер)

## Технологии
- **Backend:** Python 3.10+, Django 4.2 LTS, Django REST Framework
- **Database:** PostgreSQL (production), SQLite (development)
- **Infrastructure:** Docker, Docker Compose, Redis, Celery
- **Frontend:** HTML, CSS, Bootstrap, JavaScript

## Скриншоты
![Дашборд](screenshots/dashboard.png)
![Проекты](screenshots/projects.png)

## Установка
```bash
git clone https://github.com/ekurilova944-source/outsource-management.git
cd outsource-management
python -m venv venv
source venv/bin/activate  # или venv\Scripts\activate на Windows
pip install -r requirements.txt
cp .env.example .env  # настройте переменные окружения
python manage.py migrate
python manage.py runserver
