from flask import Flask, render_template, request, jsonify
from config import Config
from main import run_workflow

app = Flask(__name__)
app.secret_key = Config.FLASK_SECRET_KEY


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/run", methods=["POST"])
def api_run():
    data = request.get_json(force=True)

    user_input           = data.get("input", "").strip()
    cached_entity        = data.get("entity_result")        or None
    cached_orchestration = data.get("orchestration_result") or None

    if not user_input:
        return jsonify({"error": "No input provided"}), 400

    try:
        result = run_workflow(
            user_input,
            entity_result        = cached_entity,
            orchestration_result = cached_orchestration,
        )
    except Exception as exc:
        return jsonify({"error": str(exc)}), 500

    return jsonify({
        "needs_user_input":     result.needs_user_input,
        "prompt":               result.prompt,
        "route":                result.route,
        "entity_result":        result.entity_result,
        "orchestration_result": result.orchestration_result,
        "capability_result":    result.capability_result,
        "apm_result":           result.apm_result,
        "assessment_result":    result.assessment_result,
    })


# ── Neo4j KG endpoints ────────────────────────────────────────────────────

@app.route("/api/kg/capabilities", methods=["GET"])
def kg_fetch():
    """Fetch capabilities for an industry from the KG. Returns CSV."""
    industry = request.args.get("industry", "").strip()
    if not industry:
        return jsonify({"error": "industry param required"}), 400
    try:
        from utils.neo4j_client import get_kg_client
        csv_text = get_kg_client().fetch_capabilities(industry)
        return jsonify({"csv": csv_text, "found": bool(csv_text)})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/kg/capabilities", methods=["POST"])
def kg_save():
    """Save a capability CSV to the KG under a given industry."""
    data     = request.get_json(force=True)
    csv_text = data.get("csv", "").strip()
    industry = data.get("industry", "").strip()
    if not csv_text or not industry:
        return jsonify({"error": "csv and industry are required"}), 400
    try:
        from utils.neo4j_client import get_kg_client
        result = get_kg_client().save_capabilities(csv_text, industry)
        return jsonify(result)
    except Exception as e:
        return jsonify({"error": str(e)}), 500


if __name__ == "__main__":
    app.run(
        host=Config.FLASK_HOST,
        port=Config.FLASK_PORT,
        debug=Config.FLASK_DEBUG,
    )
