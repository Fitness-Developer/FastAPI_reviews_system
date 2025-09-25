FROM mongo:6.0

# Копируем скрипт инициализации
COPY init-mongo.js /docker-entrypoint-initdb.d/

EXPOSE 27017
VOLUME ["/data/db"]
