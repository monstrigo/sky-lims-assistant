from sqlalchemy.orm import Session
from sqlalchemy import delete
from models import Components, Tests, Results

def get_component(session: Session, test_id: int):
    components = session.query(Components).filter(Components.test_id == test_id).all()
    result = []
    for comp in components:
        res = session.query(Results).filter(Results.component_id == comp.id).first()
        result.append({
            'component_id': comp.id,
            'component_name': comp.name,
            'unit': comp.unit,
            'instrument': res.instrument if res else '',
            'value': res.value if res else None,
            'status': res.status if res else 'Не введен',
        })
    return result

def get_results(session: Session, test_id: int):
    component_ids = [c.id for c in session.query(Components.id).filter(Components.test_id == test_id).all()]
    if not component_ids:
        return []
    results = session.query(Results).filter(Results.component_id.in_(component_ids)).all()
    return results

def get_all_tests(session: Session):
    return session.query(Tests).all()

def create_test(session: Session, name: str):
    new_test = Tests(name=name)
    session.add(new_test)
    session.commit()
    session.refresh(new_test)
    return new_test

def create_component(session: Session, test_id: int, name: str, unit: str):
    new_component = Components(test_id=test_id, name=name, unit=unit)
    session.add(new_component)
    session.commit()
    session.refresh(new_component)
    return new_component


def save_result(session: Session, component_id: int, instrument: str, value: float):
    res = session.query(Results).filter(Results.component_id == component_id).first()
    if not res:
        res = Results(component_id=component_id, instrument=instrument, value=value)
        session.add(res)
    else:
        res.instrument = instrument
        res.value = value
    session.commit()
    session.refresh(res)
    return res

def is_test_fully_filled(session, test_id):
    components = session.query(Components).filter(Components.test_id == test_id).all()
    if not components:
        return False
    for comp in components:
        res = session.query(Results).filter(Results.component_id == comp.id).first()
        if not res or res.value is None or not res.instrument or res.instrument.strip() == "":
            return False
    return True