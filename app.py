from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
from werkzeug.security import check_password_hash, generate_password_hash
from orchestrator import calculate_ai_eligibility_score
from orchestrator_agent import orchestrator_agent
# SQLAlchemy Config
from config import Config
from models import db, User, Borrower, Loan, employment, payments, property, underwriting

# ----------------------------
#   LLaMA / Ollama Client
# ----------------------------
import ollama

app = Flask(__name__)
app.secret_key = "REPLACE_WITH_SECURE_KEY"
app.config.from_object(Config)

# Initialize SQLAlchemy
db.init_app(app)

# Force reload templates
app.config["TEMPLATES_AUTO_RELOAD"] = True
app.jinja_env.cache = {}


# -----------------------------------------
#   HOME
# -----------------------------------------
@app.route("/")
def home():
    if "user" in session:
        return f"Welcome to the lending platform, {session['user']}!"
    return redirect(url_for("login"))


# -----------------------------------------
#   LOGIN
# -----------------------------------------
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"]
        password = request.form["password"]

        user = User.query.filter_by(email=email).first()

        if not user or not check_password_hash(user.password_hash, password):
            flash("Invalid email or password.", "error")
            return redirect(url_for("login"))

        session["user"] = user.username
        session["user_id"] = user.id
        session["role"] = user.role

        return redirect(url_for("dashboard"))

    return render_template("login.html")


# -----------------------------------------
#   REGISTER
# -----------------------------------------
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form["name"]
        email = request.form["email"]
        password = request.form["password"]
        role = request.form["role"]

        existing = User.query.filter_by(email=email).first()
        if existing:
            flash("User already exists.", "error")
            return redirect(url_for("register"))

        hashed = generate_password_hash(password)

        new_user = User(
            username=name,
            email=email,
            password_hash=hashed,
            role=role
        )

        db.session.add(new_user)
        db.session.commit()

        # Create borrower profile
        if role == "borrower":
            new_borrower = Borrower(
                user_id=new_user.id,
                address="",
                city="",
                state="",
                zip=""
            )
            db.session.add(new_borrower)
            db.session.commit()

        flash("Registration successful! Please login.", "success")
        return redirect(url_for("login"))

    return render_template("registration.html")


# -----------------------------------------
#   DASHBOARD
# -----------------------------------------
@app.route("/dashboard")
def dashboard():
    if "user" not in session:
        return redirect(url_for("login"))

    user = User.query.filter_by(username=session["user"]).first()

    if not user:
        flash("User not found.", "error")
        return redirect(url_for("login"))

    name = user.username
    role = user.role

    if role == "borrower":
        return render_template("dashboard_borrower.html", name=name)
    elif role == "lender":
        return render_template("dashboard_lender.html", name=name)

    return render_template("dashboard.html", name=name, role=role)


# -----------------------------------------
#   APPLY LOAN
# -----------------------------------------
@app.route("/api/submit-loan", methods=["POST"])
def submit_loan():
    try:
        print("\n=== SUBMIT LOAN API HIT ===")

        app_data = request.json
        print("Received Payload:", app_data)

        result = orchestrator_agent(app_data)
        print("Orchestrator Result:", result)

        return jsonify(result), 200

    except Exception as e:
        print("\n🔥 ERROR in /api/submit-loan:", str(e))
        import traceback
        traceback.print_exc()

        return jsonify({"status": "FAILED", "reason": str(e)}), 500


@app.route('/borrower/apply-loan', methods=['GET', 'POST'])
def apply_loan():
    if "user_id" not in session:
        flash("Please log in first", "error")
        return redirect(url_for("login"))

    borrower = Borrower.query.filter_by(user_id=session["user_id"]).first()
    if not borrower:
        flash("Borrower profile not found!", "error")
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        try:
            # -----------------------------------------
            # Read form fields
            # -----------------------------------------
            full_name = request.form["full_name"]
            ssn_last4 = request.form["ssn_last4"]
            email = request.form["email"]

            dob = request.form["dob"]
            marital_status = request.form["marital_status"]
            dependents = request.form["dependents"]
            address = request.form["address"]
            city = request.form["city"]
            state = request.form["state"]
            zip_code = request.form["zip"]

            credit_score = request.form["credit_score"]
            defaults = request.form["defaults"]
            annual_income = request.form["annual_income"]
            other_income = request.form["other_income"]
            monthly_debt = request.form["monthly_debt"]

            employer_name = request.form["employer_name"]
            employer_address = request.form["employer_address"]
            employment_type = request.form["employment_type"]
            employment_status = request.form["employment_status"]
            annual_salary = request.form["annual_salary"]

            loan_type = request.form["loan_type"]
            loan_purpose = request.form["loan_purpose"]
            loan_amount = request.form["loan_amount"]
            interest_rate = request.form["interest_rate"]
            rate_type = request.form["rate_type"]
            term_months = request.form["term_months"]
            down_payment_amount = request.form["down_payment_amount"]
            down_payment_percent = request.form["down_payment_percent"]

            property_address = request.form["property_address"]
            property_city = request.form["property_city"]
            property_state = request.form["property_state"]
            property_zip = request.form["property_zip"]
            property_value = request.form["property_value"]
            appraisal_value = request.form["appraisal_value"]
            occupancy_type = request.form["occupancy_type"]

            # -----------------------------------------
            # Build full application payload for agents
            # -----------------------------------------
            app_data = {
                "full_name": full_name,
                "ssn_last4": ssn_last4,
                "email": email,

                "dob": dob,
                "marital_status": marital_status,
                "dependents": dependents,
                "address": address,
                "city": city,
                "state": state,
                "zip": zip_code,

                "credit_score": credit_score,
                "defaults": defaults,
                "annual_income": annual_income,
                "other_income": other_income,
                "monthly_debt": monthly_debt,

                "employer_name": employer_name,
                "employer_address": employer_address,
                "employment_type": employment_type,
                "employment_status": employment_status,
                "annual_salary": annual_salary,

                "loan_type": loan_type,
                "loan_purpose": loan_purpose,
                "loan_amount": loan_amount,
                "interest_rate": interest_rate,
                "rate_type": rate_type,
                "term_months": term_months,
                "down_payment_amount": down_payment_amount,
                "down_payment_percent": down_payment_percent,

                "property_address": property_address,
                "property_city": property_city,
                "property_state": property_state,
                "property_zip": property_zip,
                "property_value": property_value,
                "appraisal_value": appraisal_value,
                "occupancy_type": occupancy_type,

                # Attach borrower_id so DB agent can use it
                "borrower_id": borrower.borrower_id
            }

            # -----------------------------------------
            # Call Orchestrator Agent
            # -----------------------------------------
            result = orchestrator_agent(app_data)

            if result.get("status") != "SUCCESS":
                flash("Loan application failed: " + result.get("reason", "Unknown error"), "error")
                return redirect(url_for("apply_loan"))

            flash("Loan Application Submitted Successfully!", "success")
            return redirect(url_for("apply_loan"))

        except Exception as e:
            return jsonify({"error": str(e)}), 500

    return render_template("apply_loan.html")


# -----------------------------------------
#   LOAN BOT (Powered by LLaMA via Ollama)
# -----------------------------------------
@app.route("/loan-bot", methods=["POST"])
def loan_bot():
    user_message = request.json["message"]

    response = ollama.chat(
        model="llama3:8b",         # Change to any installed model
        messages=[
            {
                "role": "system",
                "content": (
                    "You are an expert mortgage advisor specializing in "
                    "FHA, USDA, VA, Jumbo, and Conventional loan guidance."
                )
            },
            {"role": "user", "content": user_message}
        ]
    )

    reply = response["message"]["content"]
    return jsonify({"reply": reply})

# -----------------------------------------
#   AI Eligibility check
# -----------------------------------------
@app.route("/ai/eligibility-check", methods=["POST"])
def eligibility_check():
    from agent_controller import handle_ai_request

    borrower_data = request.json.get("borrower")
    
    result = handle_ai_request("Check loan eligibility", borrower_data)
    
    return jsonify(result)

@app.route("/api/eligibility-score", methods=["POST"])
def eligibility_score():
    try:
        data = request.get_json()
        score = calculate_ai_eligibility_score(data)
        return jsonify({"score": score})
    except Exception as e:
        print("Error:", e)
        return jsonify({"score": 0}), 500

if __name__ == "__main__":
    app.run(debug=True)

# -----------------------------------------
#   LOGOUT
# -----------------------------------------
@app.route("/logout")
def logout():
    session.clear()
    flash("Logged out successfully.", "info")
    return redirect(url_for("login"))


# -----------------------------------------
#   RUN
# -----------------------------------------
if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    app.run(debug=True)
