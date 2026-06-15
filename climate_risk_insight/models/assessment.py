import json
import sqlite3
from datetime import datetime
from bson.objectid import ObjectId
import models

def calculate_climate_risk(company_name, location, industry, revenue, renewable_energy):
    climate_score = 0
    
    # 1. Location Risk Factors
    if location == "Coastal":
        climate_score += 30
    elif location == "Flood Prone":
        climate_score += 25
    elif location == "Drought Prone":
        climate_score += 20
    elif location == "Inland":
        climate_score += 5
        
    # 2. Industry Risk Factors
    if industry == "Agriculture":
        climate_score += 20
    elif industry == "Manufacturing":
        climate_score += 15
    elif industry == "Logistics":
        climate_score += 10
    elif industry == "Retail":
        climate_score += 5
    elif industry == "IT Services":
        climate_score += 2
        
    # 3. Revenue Risk Factor (₹1 Crore = 10,000,000)
    if revenue > 10000000:
        climate_score += 10
        
    # 4. Renewable Energy Mitigation Offset
    if renewable_energy > 50:
        climate_score -= 15
        
    # Clamp to [0, 100]
    climate_score = max(0, min(100, climate_score))
    
    # Risk Categories
    if climate_score <= 30:
        risk_category = "Low Risk"
        risk_color = "#10B981"
    elif climate_score <= 60:
        risk_category = "Moderate Risk"
        risk_color = "#F59E0B"
    else:
        risk_category = "High Risk"
        risk_color = "#EF4444"
        
    # Sustainability Score = Renewable Energy Usage Percentage / 2
    sustainability_score = renewable_energy / 2.0
    
    # Green Stability Index (GSI)
    # GSI = 100 - Climate Risk Score + Sustainability Score
    # Cap between 0 and 100.
    gsi_score = 100.0 - climate_score + sustainability_score
    gsi_score = max(0.0, min(100.0, gsi_score))
    
    # Recommendations Generation
    recommendations = []
    
    if location == "Coastal":
        recommendations.append("Construct physical flood walls, storm surges buffers, and elevate mechanical equipment.")
        recommendations.append("Acquire specialty marine/coastal property insurance to hedge against hurricane damages.")
    elif location == "Flood Prone":
        recommendations.append("Develop site drainage channels, implement bioswales, and install sub-pump grid backups.")
        recommendations.append("Position IT server hubs and raw inventory above ground floor to limit flood immersion risks.")
    elif location == "Drought Prone":
        recommendations.append("Implement water recycling loops and dry-cooling equipment to shield processes from supply halts.")
        recommendations.append("Monitor localized water reservoir levels and audit water supply lines for leak vulnerabilities.")
    elif location == "Inland":
        recommendations.append("Review local weather events and secure power supply redundant paths for storm occurrences.")

    if industry == "Agriculture":
        recommendations.append("Adopt precision irrigation grids (drip lines) and plant drought-resilient seed types.")
        recommendations.append("Incorporate cover crops to shield soil organic content and maximize soil moisture retention.")
    elif industry == "Manufacturing":
        recommendations.append("Optimize industrial boilers, recycle thermal energy waste, and transition to electrical heating loops.")
        recommendations.append("Perform weekly thermal leakage scans across distribution systems to identify heat dissipation.")
    elif industry == "Logistics":
        recommendations.append("Diversify freight dispatch and warehousing routes to evade high-frequency hazard corridors.")
        recommendations.append("Transition logistics vehicle engines to hybrid or electric drives to mitigate greenhouse impacts.")
    elif industry == "IT Services":
        recommendations.append("Establish contracts with cloud providers operating high-efficiency green server architectures.")
        recommendations.append("Deploy dynamic container balancing to move execution loads out of heatwave zones.")
    elif industry == "Retail":
        recommendations.append("Diversify retail suppliers globally to buffer inventory pipelines from localized weather closures.")
        recommendations.append("Install high-efficiency LED store displays and occupancy sensor networks to trim idle draw.")

    if renewable_energy <= 50:
        recommendations.append("Increase solar procurement via rooftop arrays or buy green power via corporate PPAs.")
    else:
        recommendations.append("Transition grid contracts to 100% clean power and evaluate on-site battery storage (BESS) systems.")
        
    if revenue > 10000000:
        recommendations.append("Engage in green bond structures or leverage corporate credit lines for physical adaptation funding.")
        
    # Fallback default if recommendations are sparse
    if len(recommendations) < 3:
        recommendations.append("Incorporate standard corporate ESG reporting metrics and establish net-zero emission timelines.")

    return {
        "company_name": company_name,
        "location": location,
        "industry": industry,
        "revenue": revenue,
        "renewable_energy": renewable_energy,
        "climate_score": climate_score,
        "risk_category": risk_category,
        "risk_color": risk_color,
        "sustainability_score": sustainability_score,
        "gsi_score": gsi_score,
        "recommendations": recommendations
    }

def save_assessment(username, assessment_data):
    created_at = datetime.utcnow()
    assessment_data["username"] = username
    
    if models.USE_MONGO:
        assessment_data["created_at"] = created_at
        try:
            res = models.db.assessments.insert_one(assessment_data)
            return str(res.inserted_id)
        except Exception as e:
            print(f"Error saving assessment to MongoDB: {e}")
            return None
    else:
        created_at_str = created_at.strftime("%Y-%m-%d %H:%M:%S")
        assessment_data["created_at"] = created_at_str
        conn = models.get_sqlite_conn()
        cursor = conn.cursor()
        try:
            cursor.execute(
                "INSERT INTO assessments (username, company_name, risk_category, data, created_at) VALUES (?, ?, ?, ?, ?)",
                (username, assessment_data.get("company_name", ""), assessment_data.get("risk_category", ""), json.dumps(assessment_data), created_at_str)
            )
            conn.commit()
            last_id = cursor.lastrowid
            return str(last_id)
        except Exception as e:
            print(f"Error saving assessment to SQLite: {e}")
            return None
        finally:
            conn.close()

def get_assessment_by_id(username, assessment_id):
    if models.USE_MONGO:
        try:
            doc = models.db.assessments.find_one({"_id": ObjectId(assessment_id), "username": username})
            if doc:
                doc["id"] = str(doc["_id"])
                del doc["_id"]
                return doc
            return None
        except Exception:
            return None
    else:
        try:
            conn = models.get_sqlite_conn()
            cursor = conn.cursor()
            cursor.execute(
                "SELECT * FROM assessments WHERE id = ? AND username = ?",
                (assessment_id, username)
            )
            row = cursor.fetchone()
            conn.close()
            if row:
                doc = json.loads(row["data"])
                doc["id"] = str(row["id"])
                return doc
            return None
        except Exception:
            return None

def get_latest_assessment(username):
    if models.USE_MONGO:
        try:
            res = models.db.assessments.find({"username": username}).sort("created_at", -1).limit(1)
            res_list = list(res)
            if res_list:
                doc = res_list[0]
                doc["id"] = str(doc["_id"])
                del doc["_id"]
                return doc
            return None
        except Exception:
            return None
    else:
        try:
            conn = models.get_sqlite_conn()
            cursor = conn.cursor()
            cursor.execute(
                "SELECT * FROM assessments WHERE username = ? ORDER BY datetime(created_at) DESC LIMIT 1",
                (username,)
            )
            row = cursor.fetchone()
            conn.close()
            if row:
                doc = json.loads(row["data"])
                doc["id"] = str(row["id"])
                return doc
            return None
        except Exception:
            return None

def get_assessments_history(username, limit=100, search_query=None, risk_category=None):
    if models.USE_MONGO:
        try:
            query = {"username": username}
            if search_query:
                query["company_name"] = {"$regex": search_query, "$options": "i"}
            if risk_category and risk_category != "All":
                query["risk_category"] = risk_category
                
            res = models.db.assessments.find(query).sort("created_at", -1).limit(limit)
            results = []
            for doc in res:
                doc["id"] = str(doc["_id"])
                del doc["_id"]
                results.append(doc)
            return results
        except Exception:
            return []
    else:
        try:
            conn = models.get_sqlite_conn()
            cursor = conn.cursor()
            
            sql = "SELECT * FROM assessments WHERE username = ?"
            params = [username]
            
            if search_query:
                sql += " AND company_name LIKE ?"
                params.append(f"%{search_query}%")
            if risk_category and risk_category != "All":
                sql += " AND risk_category = ?"
                params.append(risk_category)
                
            sql += " ORDER BY datetime(created_at) DESC LIMIT ?"
            params.append(limit)
            
            cursor.execute(sql, tuple(params))
            rows = cursor.fetchall()
            conn.close()
            
            results = []
            for row in rows:
                doc = json.loads(row["data"])
                doc["id"] = str(row["id"])
                results.append(doc)
            return results
        except Exception:
            return []

def delete_assessment(username, assessment_id):
    if models.USE_MONGO:
        try:
            res = models.db.assessments.delete_one({"_id": ObjectId(assessment_id), "username": username})
            return res.deleted_count > 0
        except Exception:
            return False
    else:
        try:
            conn = models.get_sqlite_conn()
            cursor = conn.cursor()
            cursor.execute(
                "DELETE FROM assessments WHERE id = ? AND username = ?",
                (assessment_id, username)
            )
            count = cursor.rowcount
            conn.commit()
            conn.close()
            return count > 0
        except Exception:
            return False

def get_all_assessments_for_analytics(username):
    if models.USE_MONGO:
        try:
            res = models.db.assessments.find({"username": username}).sort("created_at", 1)
            results = []
            for doc in res:
                doc["id"] = str(doc["_id"])
                del doc["_id"]
                results.append(doc)
            return results
        except Exception:
            return []
    else:
        try:
            conn = models.get_sqlite_conn()
            cursor = conn.cursor()
            cursor.execute(
                "SELECT * FROM assessments WHERE username = ? ORDER BY datetime(created_at) ASC",
                (username,)
            )
            rows = cursor.fetchall()
            conn.close()
            results = []
            for row in rows:
                doc = json.loads(row["data"])
                doc["id"] = str(row["id"])
                results.append(doc)
            return results
        except Exception:
            return []

