from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

from sqlalchemy import create_engine
from sqlalchemy.engine import URL
from sqlalchemy.orm import Session

from app.db.database import Base
from app.db.models import DeviceRow


def main() -> None:
    with TemporaryDirectory(prefix="netpulse-crud-") as directory:
        engine = create_engine(URL.create("sqlite", database=str(Path(directory) / "demo.db")))
        try:
            Base.metadata.create_all(bind=engine)
            device_id = uuid4()
            with Session(engine) as session:
                session.add(
                    DeviceRow(
                        device_id=device_id,
                        name="demo-switch",
                        device_type="switch",
                        ip_address="192.0.2.1",
                        status="online",
                    )
                )
                session.commit()
                print(f"Create: inserted sample device {device_id}.")

                device = session.get(DeviceRow, device_id)
                if device is None:
                    raise RuntimeError("The sample device was not saved.")
                print(f"Read: found {device.name} with status {device.status}.")

                device.status = "offline"
                session.commit()
                print(f"Update: changed the stored status to {device.status}.")

                session.delete(device)
                session.commit()
                if session.get(DeviceRow, device_id) is not None:
                    raise RuntimeError("The sample device was not deleted.")
                print("Delete: removed the sample device from the temporary database.")
        finally:
            engine.dispose()


if __name__ == "__main__":
    main()
