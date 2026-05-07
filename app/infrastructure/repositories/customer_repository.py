from sqlalchemy import select
from sqlalchemy.orm import Session

from app.infrastructure.models import Customer


class CustomerRepository:
    """
    Repository for accessing customers table.

    This repository only handles database operations.
    It does not validate business rules and does not render UI.
    """

    def __init__(self, session: Session) -> None:
        self.session = session

    def add(
        self,
        *,
        full_name: str,
        phone: str,
        email: str | None = None,
        address: str | None = None,
        note: str | None = None,
    ) -> Customer:
        """
        Add a new customer to the current database session.

        The caller is responsible for committing or rolling back the transaction.
        """

        customer = Customer(
            full_name=full_name,
            phone=phone,
            email=email,
            address=address,
            note=note,
        )

        self.session.add(customer)
        self.session.flush()

        return customer

    def list_all(self) -> list[Customer]:
        """
        Return all customers ordered by id ascending.
        """

        statement = select(Customer).order_by(Customer.id.asc())
        return list(self.session.scalars(statement).all())

    def get_by_id(self, customer_id: int) -> Customer | None:
        """
        Return a customer by id.

        Returns None if the customer does not exist.
        """

        return self.session.get(Customer, customer_id)

    def update(
        self,
        customer: Customer,
        *,
        full_name: str,
        phone: str,
        email: str | None,
        address: str | None,
        note: str | None,
    ) -> Customer:
        """
        Update an existing customer.

        The caller must pass a Customer instance that already exists.
        The caller is responsible for committing or rolling back the transaction.
        """

        customer.full_name = full_name
        customer.phone = phone
        customer.email = email
        customer.address = address
        customer.note = note

        self.session.flush()

        return customer