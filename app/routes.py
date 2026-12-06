"""Protected web routes for the WINDMETRICS dashboard."""

from io import BytesIO

from flask import Blueprint, abort, flash, jsonify, make_response, redirect, render_template, request, send_file, url_for
from flask_login import current_user

from .forms import AnalysisFilterForm
from .services.analysis import (
    build_charts,
    build_descriptive_statistics,
    build_results,
    filter_data,
    get_data,
    get_filter_options,
    get_quality_report,
    get_summary_metrics,
    parse_filters,
)
from .services.pipeline import run_pipeline
from .services.visualizations import ANIMATIONS, STATIC_CHARTS, animation_html, figure_bytes, build_animation_figures

main = Blueprint("main", __name__)


@main.before_request
def require_authentication():
    if not current_user.is_authenticated:
        return redirect(url_for("auth.signin", next=request.url))


def _page_data():
    try:
        filters = parse_filters(request.args)
        report = run_pipeline(filters)
        frame = report["data"]
    except ValueError as exc:
        abort(400, description=str(exc))

    return {
        "filters": filters,
        "filter_options": get_filter_options(report["cleaned_data"]),
        "frame": frame,
        "metrics": get_summary_metrics(frame),
        "charts": build_charts(frame),
        "animations": {name: figure.to_json() for name, figure in build_animation_figures(frame).items()},
        "cleaning": report["cleaning"],
        "period_comparison": report["period_comparison"],
        "filter_form": AnalysisFilterForm(),
    }


@main.get("/")
def dashboard():
    data = _page_data()
    return render_template("dashboard.html", active_page="dashboard", **data)


@main.get("/methodology")
def methodology():
    return render_template(
        "methodology.html",
        active_page="methodology",
        quality=get_quality_report(get_data()),
        filter_options=get_filter_options(get_data()),
    )


@main.get("/results")
def results():
    data = _page_data()
    return render_template(
        "results.html",
        active_page="results",
        results=build_results(data["frame"]),
        descriptive=build_descriptive_statistics(data["frame"]),
        **data,
    )


@main.get("/export.csv")
def export_csv():
    try:
        filters = parse_filters(request.args)
        frame = run_pipeline(filters)["data"]
    except ValueError as exc:
        abort(400, description=str(exc))

    output = BytesIO()
    output.write(frame.to_csv(index=False).encode("utf-8-sig"))
    response = make_response(output.getvalue())
    response.headers["Content-Type"] = "text/csv; charset=utf-8"
    response.headers["Content-Disposition"] = "attachment; filename=windmetrics_processed_results.csv"
    return response


@main.post("/analysis/run")
def run_analysis():
    form = AnalysisFilterForm()
    if not form.validate_on_submit():
        messages = [message for errors in form.errors.values() for message in errors]
        flash(" ".join(messages) or "Please check the analysis filters.", "error")
        return redirect(url_for("main.dashboard"))
    query = {}
    if form.start_date.data:
        query["start_date"] = form.start_date.data.isoformat()
    if form.end_date.data:
        query["end_date"] = form.end_date.data.isoformat()
    if form.min_speed.data is not None:
        query["min_speed"] = form.min_speed.data
    if form.max_speed.data is not None:
        query["max_speed"] = form.max_speed.data
    return redirect(url_for("main.dashboard", **query))


@main.get("/api/analysis")
def analysis_api():
    data = _page_data()
    return jsonify(
        {
            "observations": data["metrics"]["observations"],
            "cleaning": data["cleaning"],
            "results": data["period_comparison"],
            "metrics": data["metrics"],
        }
    )


@main.get("/downloads/static/<chart_name>.<file_format>")
def static_download(chart_name: str, file_format: str):
    if chart_name not in STATIC_CHARTS or file_format not in {"png", "pdf"}:
        abort(404)
    data = _page_data()
    output = figure_bytes(data["frame"], chart_name, file_format)
    return send_file(output, mimetype="image/png" if file_format == "png" else "application/pdf", as_attachment=True, download_name=f"windmetrics_{chart_name}.{file_format}")


@main.get("/downloads/animation/<animation_name>.html")
def animation_download(animation_name: str):
    if animation_name not in ANIMATIONS:
        abort(404)
    data = _page_data()
    output = BytesIO(animation_html(data["frame"], animation_name).encode("utf-8"))
    return send_file(output, mimetype="text/html", as_attachment=True, download_name=f"windmetrics_{animation_name}.html")
