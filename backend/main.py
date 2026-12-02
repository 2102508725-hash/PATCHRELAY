
from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field

from backend.database import Base, engine, get_db
from backend.models import Inventory, Reservation

# Create database tables
Base.metadata.create_all(bind=engine)

app = FastAPI(title="PatchRelay API", version="1.0")


class ReservationRequest(BaseModel):
    quantity: int = Field(gt=0)


@app.get("/")
def home():
    return {"message": "PatchRelay API is running"}


@app.get("/health")
def health():
    return {"status": "healthy"}


@app.get("/inventory")
def get_inventory(db: Session = Depends(get_db)):
    inventory = db.query(Inventory).filter(Inventory.id == 1).first()

    if not inventory:
        inventory = Inventory(id=1, available_units=5)
        db.add(inventory)
        db.commit()
        db.refresh(inventory)

    return {"available_units": inventory.available_units}


@app.post("/reservations")
def create_reservation(
    request: ReservationRequest,
    db: Session = Depends(get_db)
):
    inventory = db.query(Inventory).filter(Inventory.id == 1).first()

    if not inventory:
        inventory = Inventory(id=1, available_units=5)
        db.add(inventory)
        db.commit()
        db.refresh(inventory)

    if request.quantity > inventory.available_units:
        raise HTTPException(
            status_code=400,
            detail="Not enough inventory"
        )

    reservation = Reservation(
        quantity=request.quantity,
        status="active"
    )

    inventory.available_units -= request.quantity

    db.add(reservation)
    db.commit()
    db.refresh(reservation)

    return {
        "message": "Reservation created",
        "reservation_id": reservation.id,
        "quantity": reservation.quantity,
        "available_units": inventory.available_units
    }


@app.delete("/reservations/{reservation_id}")
def cancel_reservation(
    reservation_id: int,
    db: Session = Depends(get_db)
):
    reservation = db.query(Reservation).filter(
        Reservation.id == reservation_id
    ).first()

    if not reservation:
        raise HTTPException(status_code=404, detail="Reservation not found")

    if reservation.status == "cancelled":
        raise HTTPException(
            status_code=409,
            detail="Reservation already cancelled"
        )

    inventory = db.query(Inventory).filter(Inventory.id == 1).first()

    reservation.status = "cancelled"
    inventory.available_units += reservation.quantity

    db.commit()

    return {
        "message": "Reservation cancelled",
        "reservation_id": reservation.id,
        "available_units": inventory.available_units
    }


@app.post("/reset")
def reset_database(db: Session = Depends(get_db)):
    db.query(Reservation).delete()

    inventory = db.query(Inventory).filter(Inventory.id == 1).first()

    if inventory:
        inventory.available_units = 5
    else:
        db.add(Inventory(id=1, available_units=5))

    db.commit()

    return {"message": "Database reset", "available_units": 5}
