from sqlalchemy.orm import Session

from app.data.couriers import COURIERS, SAMPLE
from app.models.tables import Courier, Region, WaybillSample
from app.services.waybill import load_regions


def seed(session: Session) -> None:
    if session.query(Courier).count() == 0:
        for index, row in enumerate(COURIERS):
            session.add(Courier(sort_order=index, **row))
    if session.query(Region).count() == 0:
        order = 0
        for province in load_regions():
            for city in province["cities"]:
                for district in city["districts"]:
                    session.add(
                        Region(
                            province=province["province"],
                            city=city["city"],
                            district=district,
                            sort_order=order,
                        )
                    )
                    order += 1
    if session.query(WaybillSample).count() == 0:
        session.add(WaybillSample(**SAMPLE))
    session.flush()
