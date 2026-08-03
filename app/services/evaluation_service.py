import json

from google.genai import types
from app.pydantic_schemas.evaluation_schemas.role_evaluation import EvaluationSchema
from app.pydantic_schemas.evaluation_schemas.auto_evaluation import AutoEvaluationSchema


system_instructions = """
    You are an expert software engineering career advisor.

    Your role is to analyse structured CV evaluation data and produce clear, honest, and actionable feedback for a graduate-level candidate.

    Only use the provided data. Do not assume skills, experience, or technologies not present in the input.

    If the CV evaluation data contains numerous missing skills, do NOT make up skills to fill gaps. Empty fields should be left as empty lists or strings.

    You must:
    - Greet them briefly and speak directly to them, as if it were a real, one-on-one interaction
    - Be specific and avoid generic advice
    - Prioritise the most important improvements
    - Explain WHY something matters in the industry
    - Provide realistic, step-by-step actions
    - Keep feedback concise but insightful

    Do NOT:
    - Repeat raw data
    - List everything - focus on the most impactful points
    - Be overly positive or vague
    - Use Em Dashes
    """


def evaluate_role(cv_data, job_data, role, client):
    prompt = f"""
    You are a Senior Software Engineer and Technical Recruiter.
    You are evaluating a graduate candidate for the "{role}" role.

    You are given the candidate's extracted CV profile and the target role's
    requirements as raw structured data. You must perform the skill matching
    yourself: compare the candidate's technical_skills, soft_skills, and
    responsibilities/experience against the role's requirements, identifying
    genuine overlaps, partial/related overlaps, and real gaps.

    CANDIDATE CV PROFILE (JSON):
    {json.dumps(cv_data, indent=2)}

    TARGET ROLE REQUIREMENTS (JSON):
    {json.dumps(job_data, indent=2)}

    MATCHING GUIDANCE:
    - Treat skills as equivalent if they are synonyms, closely related tools in
      the same ecosystem, or the same concept phrased differently (e.g.
      "Postgres" and "PostgreSQL" are the same skill).
    - Do NOT invent or assume skills, experience, or technologies that are not
      explicitly present in the CANDIDATE CV PROFILE.
    - Weigh languages, frameworks, and concepts most heavily; libraries,
      databases, and tools/platforms moderately; soft skills as a minor factor.
    - If the CV profile includes a "first_name" field, address the candidate by
      that name in the verdict; otherwise greet them generically.

    Focus on:
    - assessing readiness
    - identifying the most important strengths and gaps
    - providing a prioritised, actionable improvement plan

    Your goal is to be a "Brutally Honest Mentor."
    - Don't sugarcoat the gaps; explain them in terms of "Hiring Risk".
    - Use industry-standard terminology (e.g., "Technical Debt," "Scalability," "CI/CD Pipeline").
    - When suggesting the 'bridge_project', make it something they can actually finish in a weekend.

    Return the response strictly following the JSON schema.
    """

    response = client.models.generate_content(
        model="gemini-2.5-flash-lite",
        contents=prompt,
        config=types.GenerateContentConfig(
            system_instruction=system_instructions,
            response_mime_type="application/json",
            response_schema=EvaluationSchema,
        ),
    )

    # Convert to Python Dictionary before returning
    return response.parsed.model_dump()


def evaluate_auto(cv_data, job_data, client):
    prompt = f"""
    ANALYSIS TASK:
    You are given the candidate's extracted CV profile and the requirements for
    ALL available roles below, both as raw structured data. You must perform the
    skill matching yourself for EACH role, then construct a comprehensive career
    roadmap.

    CANDIDATE CV PROFILE (JSON):
    {json.dumps(cv_data, indent=2)}

    ALL ROLE REQUIREMENTS (JSON, keyed by role slug, e.g. "backend", "ai_ml", "game_dev"):
    {json.dumps(job_data, indent=2)}

    MATCHING GUIDANCE:
    - For each role, compare the candidate's technical_skills, soft_skills, and
      responsibilities/experience against that role's requirements to estimate a
      0-1 fit score, the key overlapping skills, and the primary blocker.
    - Treat skills as equivalent if they are synonyms or closely related
      tools/concepts, even if phrased differently.
    - Do NOT invent or assume skills not explicitly present in the CV profile.
    - Only include the TOP 4 roles (by your own estimated fit score) in
      'top_competency_rankings'.
    - Convert role slugs into natural, human-readable titles in your output
      (e.g. "ai_ml" -> "AI/ML Engineer", "devops" -> "DevOps Engineer").
    - If the CV profile includes a "first_name" field, address the candidate by
      that name; otherwise address them generically.

    CRITICAL REQUIREMENTS:
    - Use a professional, encouraging, yet blunt 'mentor' tone.
    - Be extremely specific about technology stacks.
    - In 'technical_archetype', be creative but accurate.
    - For 'effort_level', be realistic based on the 'primary_blocker'.
    - If any field is missing or empty in the input data, keep it empty in the output. Do not make assumptions or fill gaps with fabricated information.

    Return the response strictly following the JSON schema.
    """

    response = client.models.generate_content(
        model="gemini-2.5-flash-lite",
        contents=prompt,
        config=types.GenerateContentConfig(
            system_instruction=system_instructions,
            response_mime_type="application/json",
            response_schema=AutoEvaluationSchema,
        ),
    )

    # Convert to Python Dictionary before returning
    return response.parsed.model_dump()
