from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from routes.auth import login_required
from models.assessment import (
    calculate_climate_risk,
    save_assessment,
    get_latest_assessment,
    get_assessments_history,
    get_assessment_by_id,
    get_all_assessments_for_analytics
)
from datetime import datetime

main_bp = Blueprint('main', __name__)

@main_bp.route("/")
def index():
    return render_template("index.html")

@main_bp.route("/dashboard")
@login_required
def dashboard():
    username = session["username"]
    latest = get_latest_assessment(username)
    history = get_assessments_history(username, limit=5)
    
    # Calculate GSI status class
    gsi_class = "gsi-low"
    if latest:
        gsi_val = latest.get("gsi_score", 0)
        # Cap is 100 as per new prompt guidelines, so let's adjust status bounds:
        # e.g., low: <40, mod: 40-70, high: >70
        if gsi_val >= 70:
            gsi_class = "gsi-high"
        elif gsi_val >= 40:
            gsi_class = "gsi-mod"
            
    return render_template(
        "dashboard.html",
        active_page="dashboard",
        latest=latest,
        history=history,
        gsi_class=gsi_class
    )

@main_bp.route("/assess", methods=["GET", "POST"])
@login_required
def assess():
    if request.method == "POST":
        company_name = str(request.form.get("company_name", "")).strip()
        location = str(request.form.get("location", "Inland")).strip()
        industry = str(request.form.get("industry", "IT Services")).strip()
        
        # Valid options lists
        allowed_locations = {"Inland", "Coastal", "Flood Prone", "Drought Prone"}
        allowed_industries = {"IT Services", "Retail", "Logistics", "Agriculture", "Manufacturing"}
        
        # Validation checks
        if not company_name:
            flash("Company Name is required.", "danger")
            return render_template("form.html", active_page="assess", company_name=company_name, location=location, industry=industry)
            
        if len(company_name) > 100:
            flash("Company Name must be under 100 characters.", "danger")
            return render_template("form.html", active_page="assess", company_name=company_name, location=location, industry=industry)
            
        if location not in allowed_locations:
            flash("Invalid location exposure selection.", "danger")
            return render_template("form.html", active_page="assess", company_name=company_name, location=location, industry=industry)
            
        if industry not in allowed_industries:
            flash("Invalid industry sector classification.", "danger")
            return render_template("form.html", active_page="assess", company_name=company_name, location=location, industry=industry)
            
        try:
            revenue_val = request.form.get("revenue", "0")
            revenue = float(revenue_val)
            if revenue < 0:
                raise ValueError("Revenue cannot be negative.")
            if revenue > 1e15:
                raise ValueError("Revenue exceeds maximum allowable limit.")
        except ValueError as e:
            flash(str(e) if "cannot" in str(e) or "exceeds" in str(e) else "Revenue must be a valid positive number.", "danger")
            return render_template("form.html", active_page="assess", company_name=company_name, location=location, industry=industry, revenue=revenue_val)
            
        try:
            renewable_val = request.form.get("renewable_energy", "0")
            renewable_energy = float(renewable_val)
            if renewable_energy < 0 or renewable_energy > 100:
                raise ValueError("Renewable Energy percentage must be between 0 and 100.")
        except ValueError as e:
            flash(str(e) if "percentage" in str(e) else "Renewable energy must be a number between 0 and 100.", "danger")
            return render_template("form.html", active_page="assess", company_name=company_name, location=location, industry=industry, revenue=revenue, renewable_energy=renewable_val)
            
        # Run Risk Assessment
        results = calculate_climate_risk(
            company_name=company_name,
            location=location,
            industry=industry,
            revenue=revenue,
            renewable_energy=renewable_energy
        )
        
        # Save to database
        username = session["username"]
        assessment_id = save_assessment(username, results)
        flash("Climate Risk Assessment completed successfully!", "success")
        return redirect(url_for('main.results', id=assessment_id))
        
    return render_template("form.html", active_page="assess")

@main_bp.route("/results/<id>")
@login_required
def results(id):
    username = session["username"]
    assessment = get_assessment_by_id(username, id)
    
    if not assessment:
        flash("Assessment record not found.", "danger")
        return redirect(url_for('main.dashboard'))
        
    return render_template("results.html", assessment=assessment, active_page="history")

@main_bp.route("/history")
@login_required
def history():
    username = session["username"]
    search_query = request.args.get("search", "").strip()
    risk_category = request.args.get("risk_category", "All")
    
    records = get_assessments_history(
        username=username,
        limit=100,
        search_query=search_query,
        risk_category=risk_category
    )
    
    return render_template(
        "history.html",
        active_page="history",
        records=records,
        search_query=search_query,
        risk_category=risk_category
    )

@main_bp.route("/analytics")
@login_required
def analytics():
    username = session["username"]
    records = get_all_assessments_for_analytics(username)
    
    # Prepare aggregated values for Chart.js
    risk_distribution = {"Low Risk": 0, "Moderate Risk": 0, "High Risk": 0}
    monthly_trend = {} # Key: YYYY-MM, Value: count
    industry_scores = {} # Key: Industry, Value: [total_score, count]
    
    # Average factor weights
    factor_averages = {
        "Location Risk": 0,
        "Industry Risk": 0,
        "Revenue Exposure": 0,
        "Renewable Energy Offset": 0
    }
    
    for r in records:
        cat = r.get("risk_category", "Low Risk")
        risk_distribution[cat] = risk_distribution.get(cat, 0) + 1
        
        # Parse Month
        dt = r.get("created_at")
        if dt:
            if isinstance(dt, datetime):
                month_key = dt.strftime("%Y-%m")
            else:
                try:
                    dt_obj = datetime.strptime(str(dt)[:19], "%Y-%m-%d %H:%M:%S")
                    month_key = dt_obj.strftime("%Y-%m")
                except Exception:
                    month_key = str(dt)[:7]
            monthly_trend[month_key] = monthly_trend.get(month_key, 0) + 1
                
        # Industry averages
        ind = r.get("industry", "IT Services")
        score = r.get("climate_score", 0)
        if ind not in industry_scores:
            industry_scores[ind] = []
        industry_scores[ind].append(score)
        
        # Factor averages summation
        loc = r.get("location", "")
        if loc == "Coastal":
            factor_averages["Location Risk"] += 30
        elif loc == "Flood Prone":
            factor_averages["Location Risk"] += 25
        elif loc == "Drought Prone":
            factor_averages["Location Risk"] += 20
            
        ind_val = r.get("industry", "")
        if ind_val == "Agriculture":
            factor_averages["Industry Risk"] += 20
        elif ind_val == "Manufacturing":
            factor_averages["Industry Risk"] += 15
            
        rev = r.get("revenue", 0)
        if rev > 10000000:
            factor_averages["Revenue Exposure"] += 10
            
        ren = r.get("renewable_energy", 0)
        if ren > 50:
            factor_averages["Renewable Energy Offset"] += 15
            
    # Compute industry averages
    ind_labels = []
    ind_data = []
    for k, v in industry_scores.items():
        ind_labels.append(k)
        ind_data.append(round(sum(v) / len(v), 1))
        
    # Sort monthly trends
    monthly_labels = sorted(list(monthly_trend.keys()))
    monthly_data = [monthly_trend[m] for m in monthly_labels]
    
    # Standardize factors by record count
    record_count = len(records) or 1
    factor_labels = list(factor_averages.keys())
    factor_data = [round(factor_averages[f] / record_count, 1) for f in factor_labels]
    
    analytics_data = {
        "risk_dist_labels": list(risk_distribution.keys()),
        "risk_dist_data": list(risk_distribution.values()),
        "monthly_labels": monthly_labels,
        "monthly_data": monthly_data,
        "industry_labels": ind_labels,
        "industry_data": ind_data,
        "factor_labels": factor_labels,
        "factor_data": factor_data
    }
    
    return render_template(
        "analytics.html",
        active_page="analytics",
        analytics_data=analytics_data,
        has_records=len(records) > 0
    )
