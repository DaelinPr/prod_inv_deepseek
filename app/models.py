from app import db

class Room(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    number = db.Column(db.String(10), unique=True, nullable=False)
    name = db.Column(db.String(100), nullable=False)
    teacher = db.Column(db.String(100))
    equipment = db.relationship('Equipment', backref='location', lazy=True, cascade="all, delete-orphan")

    def __repr__(self):
        return f'<Кабинет {self.number}: {self.name}>'

class Equipment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    model = db.Column(db.String(100))
    inventory_number = db.Column(db.String(50), unique=True)
    serial_number = db.Column(db.String(50))
    purchase_date = db.Column(db.Date)
    status = db.Column(db.String(20), default="Работает")
    room_id = db.Column(db.Integer, db.ForeignKey('room.id'), nullable=False)

    def __repr__(self):
        return f'<Оборудование {self.name} ({self.inventory_number})>'