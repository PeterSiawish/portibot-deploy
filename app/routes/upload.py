from flask import Blueprint, render_template, request, current_app, redirect, url_for

from app.utilities.cv_upload_utils import validate_file
from app.utilities.session_handling import create_session
from app.services.file_services import save_file, delete_file
from app.services.cv_services import extract_text
from app.services.text_processing_service import clean_text
from app.services.skill_extraction import extract_skills
from app.services.evaluation_service import evaluate_role, evaluate_auto
from app.services.portfolio_generation import generate_portfolio
from app.services.hide_pii import redact_cv

from app.services.job_data import JOB_DATA

upload = Blueprint("upload", __name__)


@upload.route("/upload", methods=["GET", "POST"])
def upload_page():
    if request.method == "POST":
        file = request.files.get("cv")
        role = request.form.get("role")
        consent = request.form.get("consent")

        if consent != "true":
            return render_template(
                "error.html", message="You must consent to the terms and conditions."
            )

        if not role:
            return render_template("error.html", message="Invalid job role selected.")

        is_valid, message = validate_file(file)

        if not is_valid:
            return render_template("error.html", message=message)

        file_path = save_file(file)
        try:
            text = extract_text(file_path)

            if text is None or text.strip() == "":
                return render_template(
                    "error.html",
                    message="Looks like your CV is empty or contains unsupported content. Please check your file and try again.",
                )

            # Redact PII from the CV text
            text, first_name = redact_cv(text)

            # Basic text cleaning
            text = clean_text(text)

            gemini_client = current_app.gemini_client
            cv_data = extract_skills(text, gemini_client)
            cv_data["first_name"] = first_name

            if role != "auto":
                evaluation = evaluate_role(cv_data, JOB_DATA[role], role, gemini_client)
            else:
                evaluation = evaluate_auto(cv_data, JOB_DATA, gemini_client)

            website = generate_portfolio(cv_data, gemini_client)

            session_data = {"evaluation": evaluation, "website": website, "role": role}

            session_id = create_session(session_data)

            return redirect(url_for("results.show_results", session_id=session_id))
        except RuntimeError as e:
            return render_template("error.html", message=str(e))
        except Exception:
            current_app.logger.exception("Upload pipeline failed")
            return render_template(
                "error.html",
                message="Something went wrong while processing your CV. Please try again.",
            )
        finally:
            delete_file(file_path)

    if request.method == "GET":
        return render_template("upload.html")
