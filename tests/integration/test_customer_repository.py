from app.infrastructure.database import SessionLocal, init_db
from app.infrastructure.repositories.customer_repository import CustomerRepository


def test_add_customer_and_list_all() -> None:
    init_db()

    session = SessionLocal()

    try:
        repository = CustomerRepository(session)

        customer = repository.add(
            full_name="Nguyễn Văn An",
            phone="0901234567",
            email="an@example.com",
            address="Quận 1, TP.HCM",
            note="Khách quen",
        )

        customers = repository.list_all()

        assert customer.id is not None
        assert any(item.id == customer.id for item in customers)
        assert any(item.full_name == "Nguyễn Văn An" for item in customers)
        assert any(item.phone == "0901234567" for item in customers)

    finally:
        session.rollback()
        session.close()


def test_get_by_id_returns_customer_when_exists() -> None:
    init_db()

    session = SessionLocal()

    try:
        repository = CustomerRepository(session)

        customer = repository.add(
            full_name="Trần Thị Bình",
            phone="0912345678",
            email=None,
            address="Hà Nội",
            note="Hay mua sách kỹ năng",
        )

        found_customer = repository.get_by_id(customer.id)

        assert found_customer is not None
        assert found_customer.id == customer.id
        assert found_customer.full_name == "Trần Thị Bình"
        assert found_customer.phone == "0912345678"

    finally:
        session.rollback()
        session.close()


def test_get_by_id_returns_none_when_not_exists() -> None:
    init_db()

    session = SessionLocal()

    try:
        repository = CustomerRepository(session)

        found_customer = repository.get_by_id(999999)

        assert found_customer is None

    finally:
        session.rollback()
        session.close()


def test_update_customer() -> None:
    init_db()

    session = SessionLocal()

    try:
        repository = CustomerRepository(session)

        customer = repository.add(
            full_name="Old Name",
            phone="0900000000",
            email="old@example.com",
            address="Old Address",
            note="Old note",
        )

        updated_customer = repository.update(
            customer,
            full_name="New Name",
            phone="0999999999",
            email="new@example.com",
            address="New Address",
            note="New note",
        )

        assert updated_customer.id == customer.id
        assert updated_customer.full_name == "New Name"
        assert updated_customer.phone == "0999999999"
        assert updated_customer.email == "new@example.com"
        assert updated_customer.address == "New Address"
        assert updated_customer.note == "New note"

    finally:
        session.rollback()
        session.close()