from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from pydantic import BaseModel
from database import get_connection
from auth import get_current_user
from notify import send_report_email

router = APIRouter()

REPORT_CATEGORIES = [
    "Scam or suspicious listing",
    "Prohibited or unsafe item",
    "Harassment or abusive messages",
    "Something isn't working",
    "Other",
]


class ReportRequest(BaseModel):
    category: str
    details: str
    product_id: int | None = None


@router.post("/reports", status_code=201)
def create_report(report: ReportRequest, background_tasks: BackgroundTasks, user=Depends(get_current_user)):
    details = report.details.strip()

    if report.category not in REPORT_CATEGORIES:
        raise HTTPException(status_code=422, detail="Please choose what the problem is")
    if len(details) < 10:
        raise HTTPException(status_code=422, detail="Please describe the problem in at least 10 characters")
    if len(details) > 2000:
        raise HTTPException(status_code=422, detail="Please keep the description under 2000 characters")

    conn = get_connection()
    cur = conn.cursor()

    listing = None

    try:
        if report.product_id is not None:
            cur.execute(
                """
                SELECT products.product_id, products.name, products.price, products.category,
                    products.condition, users.email AS seller_email
                FROM products
                JOIN users ON users.user_id = products.seller_id
                WHERE product_id = %s
                """,
                (report.product_id,),
            )
            listing = cur.fetchone()
            if listing is None:
                raise HTTPException(status_code=404, detail="That listing does not exist")

        cur.execute(
            """
            INSERT INTO reports (reporter_id, product_id, category, details)
            VALUES (%s, %s, %s, %s)
            RETURNING report_id, product_id, category, details, status, created_at
            """,
            (user["user_id"], report.product_id, report.category, details),
        )
        new_report = cur.fetchone()
        conn.commit()
    finally:
        cur.close()
        conn.close()

    background_tasks.add_task(send_report_email, new_report, user["email"], listing)

    return new_report


@router.get("/reports/mine")
def list_my_reports(user=Depends(get_current_user)):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT reports.report_id, reports.category, reports.details, reports.status,
            reports.created_at, products.name AS product_name
        FROM reports
        LEFT JOIN products ON products.product_id = reports.product_id
        WHERE reports.reporter_id = %s
        ORDER BY reports.created_at DESC
        """,
        (user["user_id"],),
    )
    reports = cur.fetchall()
    cur.close()
    conn.close()

    return reports
