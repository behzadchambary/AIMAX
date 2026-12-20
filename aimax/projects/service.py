from ..extensions import db
from ..models import Project
def create_project(owner_id,name,project_type,data=None):
    item=Project(owner_id=owner_id,name=name,project_type=project_type,data=data or {})
    db.session.add(item);db.session.commit();return item
