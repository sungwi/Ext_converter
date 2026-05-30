from flask import Flask

from interfaces.line_bot import line_bot_bp

app = Flask(__name__)
app.register_blueprint(line_bot_bp)

if __name__ == "__main__":
    app.run()
