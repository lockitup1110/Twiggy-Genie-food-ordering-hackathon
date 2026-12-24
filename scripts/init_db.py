from backend.app.database import Base, engine
from backend.app.models import Restaurant, Dish, User


def init_db():

    print("Creating database tables...")

    Base.metadata.create_all(bind=engine)

    print("Database tables created successfully!")


if __name__ == "__main__":
    init_db()