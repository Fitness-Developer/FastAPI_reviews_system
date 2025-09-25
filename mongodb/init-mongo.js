db = db.getSiblingDB('demo_db');

// Создаем пользователя для приложения
db.createUser({
  user: "demo_user",
  pwd: "demo_password",
  roles: [{ role: "readWrite", db: "demo_db" }]
});

// Создаем коллекции
db.createCollection('products');
db.createCollection('users');
db.createCollection('reviews');
db.createCollection('review_media');
db.createCollection('review_messages');

// Продукты
db.products.insertMany([
  { name: "iPhone 15", description: "Новый смартфон", price: 1200 },
  { name: "MacBook Pro", description: "Ноутбук для разработчиков", price: 2500 },
  { name: "AirPods Pro", description: "Беспроводные наушники", price: 250 }
]);

// Пользователи
db.users.insertMany([
  {
    username: "admin",
    password: "8c6976e5b5410415bde908bd4dee15dfb167a9c873fc4bb8a81f6f2ab448a918",
    role: "admin",
    email: "admin@example.com"
  },
  {
    username: "john_doe",
    password: "5e884898da28047151d0e56f8dc6292773603d0d6aabbdd62a11ef721d1542d8",
    role: "user",
    email: "mastertri97@gmail.com"
  }
]);

// Шаблоны сообщений для Kafka + email
db.review_messages.insertMany([
  {
    status: "approved",
    kafka_message: "Отзыв одобрен",
    email_subject: "Ваш отзыв одобрен!",
    email_body: "Спасибо за ваш отзыв:\n\n{{comment}}"
  },
  {
    status: "rejected",
    kafka_message: "Отзыв отклонён",
    email_subject: "Ваш отзыв отклонён",
    email_body: "Ваш отзыв был отклонён. Причина: {{moderator_comment}}"
  }
]);

print('MongoDB initialized with demo data and review messages');