# 1) Установи зависимости
pip install -r requirements.txt

# 2) Поднимите публичный URL к своему локальному порту (5050)
npx localtunnel --port 5050

export PUBLIC_URL="https://<ваш-домен>/second_part"
export PORT=5050
# при необходимости можно переопределить API_URL
# export API_URL="https://test.icorp.uz/interview.php"
