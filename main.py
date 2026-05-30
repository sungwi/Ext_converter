from dotenv import load_dotenv
load_dotenv()

from api.index import app

if __name__ == "__main__":
    app.run(debug=False, port=8080)
