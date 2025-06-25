# Calendario
FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE 1
ENV PYTHONUNBUFFERED 1


# Imposta Workdir e aggiorna
WORKDIR /app
RUN apt update && apt upgrade -y
RUN apt update && apt install exa -y 



# Copia i file dei requisiti e installa le dipendenze
COPY requirements.txt .
RUN pip install --upgrade pip && pip install -r requirements.txt


# Copia il resto del codice
COPY . .

RUN chmod +x entrypoint.sh

# Imposta l'entrypoint e il comando di avvio
#ENTRYPOINT ["/entrypoint.sh"]