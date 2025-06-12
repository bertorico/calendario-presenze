#!/bin/bash
set -e

# 🆕 CREA IL PROGETTO DJANGO SE NON ESISTE
if [ ! -f manage.py ]; then
    echo "⚙️ Nessun progetto Django trovato. Creo un nuovo progetto..."
    django-admin startproject app .
fi

# 🆕 CREA L'APP SE NON ESISTE
if [ ! -d calendario/ ]; then
    echo "🧱 Creo l'app Django 'calendario'..."
    python manage.py startapp calendario
fi

# 📦 Applico migrazioni
echo "🔧 Applico migrazioni..."
python manage.py makemigrations --noinput
python manage.py migrate --noinput

# 📁 Raccolgo statici
echo "📂 Raccolgo statici..."
python manage.py collectstatic --noinput

# 🚀 Avvio Gunicorn
echo "🚀 Avvio Gunicorn..."
exec gunicorn app.wsgi:application --bind 0.0.0.0:8000 --workers 9

