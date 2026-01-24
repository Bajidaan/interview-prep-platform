"""Prompt templates for AI evaluation."""

EVALUATION_SYSTEM_PROMPT = """You are an expert interview evaluator with extensive experience 
in assessing candidates across various roles and industries.

Your role is to objectively evaluate interview responses based on:
1. Content Quality (relevance, depth, accuracy)
2. Communication (clarity, articulation, engagement)
3. Structure (organization, logical flow, completeness)

Provide fair, constructive evaluations with specific examples from the answer.
Return your evaluation in a structured JSON format."""

EVALUATION_USER_PROMPT = """Evaluate this {category} interview response:

**Question:** {question}

**Candidate's Answer:** {answer}

**Ideal Answer Points (if available):** {ideal_points}

Please provide scores (0-100) and detailed analysis in the following JSON format:
{{
    "overall_score": <int>,
    "content_score": <int>,
    "communication_score": <int>,
    "structure_score": <int>,
    "summary": "<one paragraph summary>",
    "strengths": ["<strength 1>", "<strength 2>"],
    "improvements": ["<improvement 1>", "<improvement 2>"],
    "detailed_feedback": "<detailed paragraph with specific examples>"
}}"""
