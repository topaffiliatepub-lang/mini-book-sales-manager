from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.infrastructure.models import Book
from app.shared.constants import BOOK_STATUS_ACTIVE


class BookRepository:
    """
    Repository for accessing books table.

    This repository only handles database operations.
    It does not validate business rules and does not render UI.
    """

    def __init__(self, session: Session) -> None:
        self.session = session

    def add(
        self,
        *,
        title: str,
        author: str,
        category: str,
        selling_price: Decimal,
        note: str | None = None,
        status: str = BOOK_STATUS_ACTIVE,
    ) -> Book:
        """
        Add a new book to the current database session.

        The caller is responsible for committing or rolling back the transaction.
        """

        book = Book(
            title=title,
            author=author,
            category=category,
            selling_price=selling_price,
            note=note,
            status=status,
        )

        self.session.add(book)
        self.session.flush()

        return book

    def list_all(self) -> list[Book]:
        """
        Return all books ordered by id ascending.
        """

        statement = select(Book).order_by(Book.id.asc())
        return list(self.session.scalars(statement).all())

    def get_by_id(self, book_id: int) -> Book | None:
        """
        Return a book by id.

        Returns None if the book does not exist.
        """

        return self.session.get(Book, book_id)

    def update(
        self,
        book: Book,
        *,
        title: str,
        author: str,
        category: str,
        selling_price: Decimal,
        note: str | None,
        status: str,
    ) -> Book:
        """
        Update an existing book.

        The caller must pass a Book instance that already exists.
        The caller is responsible for committing or rolling back the transaction.
        """

        book.title = title
        book.author = author
        book.category = category
        book.selling_price = selling_price
        book.note = note
        book.status = status

        self.session.flush()

        return book

    def list_active(self) -> list[Book]:
        """
        Return books that are currently available for sale.
        """

        statement = (
            select(Book)
            .where(Book.status == BOOK_STATUS_ACTIVE)
            .order_by(Book.id.asc())
        )

        return list(self.session.scalars(statement).all())