from app import app, db, User, KpiSummary

def upsert_user(emp, name, email, role, password, kpis):
    u = User.query.filter_by(employee_code=emp).first()
    if not u:
        u = User(employee_code=emp, name=name, email=email, role=role)
        u.set_password(password)
        db.session.add(u)
        print("Added user:", emp)
    else:
        print("User exists:", emp)

    kpi = KpiSummary.query.filter_by(employee_code=emp).first()
    if not kpi:
        kpi = KpiSummary(employee_code=emp, **kpis)
        db.session.add(kpi)
        print("Added KPI:", emp)
    else:
        for k, v in kpis.items():
            setattr(kpi, k, v)
        print("Updated KPI:", emp)

def seed():
    with app.app_context():
        db.create_all()

        upsert_user(
            emp="E1001", name="Vikash Vikash", email="vikash@example.com",
            role="Admin", password="StrongPass!23",
            kpis=dict(points_earned=1400, target_points=2500, leading_total=700, lagging_total=400, bq_total=130)
        )
        upsert_user(
            emp="E1002", name="Ritu Sharma", email="ritu@example.com",
            role="User", password="Pass@123",
            kpis=dict(points_earned=950, target_points=2000, leading_total=420, lagging_total=380, bq_total=150)
        )
        upsert_user(
            emp="E1003", name="Aman Verma", email="aman@example.com",
            role="User", password="Pass@123",
            kpis=dict(points_earned=1780, target_points=2200, leading_total=800, lagging_total=700, bq_total=280)
        )

        db.session.commit()
        print("Seed complete.")

if __name__ == "__main__":
    seed()
