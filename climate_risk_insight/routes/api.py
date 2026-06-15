import io
from flask import Blueprint, jsonify, session, send_file, flash, redirect, url_for
from routes.auth import login_required
from models.assessment import delete_assessment, get_assessment_by_id
from report_generator import generate_pdf_report
from datetime import datetime

api_bp = Blueprint('api', __name__)

@api_bp.route("/delete-assessment/<id>", methods=["POST"])
@login_required
def delete_assessment_route(id):
    username = session["username"]
    success = delete_assessment(username, id)
    if success:
        return jsonify({"success": True, "message": "Assessment record deleted successfully."})
    return jsonify({"success": False, "message": "Failed to delete record."}), 400

@api_bp.route("/download-pdf/<id>")
@login_required
def download_pdf(id):
    username = session["username"]
    assessment = get_assessment_by_id(username, id)
    
    if not assessment:
        flash("Assessment record not found.", "danger")
        return redirect(url_for('main.dashboard'))
        
    pdf_bytes = generate_pdf_report(assessment)
    
    company_name_safe = assessment.get('company_name', 'Report').replace(' ', '_')
    filename = f"ClimateRisk_Insight_Report_{company_name_safe}_{datetime.now().strftime('%Y%m%d')}.pdf"
    
    return send_file(
        io.BytesIO(pdf_bytes),
        mimetype='application/pdf',
        as_attachment=True,
        download_name=filename
    )
