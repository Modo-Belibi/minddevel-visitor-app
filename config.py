import os

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'une-cle-secrete-vraiment-aleatoire-et-longue'
    SQLALCHEMY_DATABASE_URI = 'postgresql://postgres:GerardetLydie98@localhost/minddevel_db'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
