Копируй репо-ий

git clone https://github.com/the-magister-yoda/wellness_app.git

Создай .env файл и заполни эти поля

OPENAI_API_KEY=
OPENAI_MODEL=

Установи зависимости и запускай 

python -m venv venv
source venv/bin/activate 
pip install -r requirements.txt
uvicorn app.main:app --reload


Так же можешь запустить через докер

Соберите Docker-образ

docker build -t wellness-llm-service 


Запустите контейнер, передав API ключ:

docker run -p 8000:8000 --env OPENAI_API_KEY="your-key-here" test_task