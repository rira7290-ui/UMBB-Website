
from datetime import datetime
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


class Department(db.Model):
    __tablename__ = "departments"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False, unique=True)
    description = db.Column(db.Text, nullable=False)


class Announcement(db.Model):
    __tablename__ = "announcements"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    category = db.Column(db.String(100), nullable=False)
    content = db.Column(db.Text, nullable=False)
    image_filename = db.Column(db.String(255), nullable=True)
    created_at = db.Column(
        db.DateTime,
        nullable=False,
        default=datetime.utcnow
  
  )




#from flask_sqlalchemy import SQLAlchemy
#rom datetime import datetime, timezone

#db = SQLAlchemy()


#class Department(db.Model):

 #   __tablename__ = "departments"

  #  id = db.Column(db.Integer, primary_key=True)

#    name = db.Column(
 #       db.String(100),
  #      nullable=False,
   #     unique=True
    #)

   # description = db.Column(
    #    db.Text,
     #   nullable=False
   # )


#class Announcement(db.Model):

 #   __tablename__ = "announcements"

  #  id = db.Column(db.Integer, primary_key=True)

   # title = db.Column(
    #    db.String(200),
     #   nullable=False
    #)

    #content = db.Column(
      #  db.Text,
       # nullable=False
    #)

   # category = db.Column(
   #     db.String(50),
   #     nullable=False
   # )

   # image_filename = db.Column(
   #     db.String(255),
   #     nullable=True
   # )

   # created_at = db.Column(
   #     db.DateTime(timezone=True),
   #     default=lambda: datetime.now(timezone.utc),
   #     nullable=False
   # )
    
