from langchain_core.tools import tool

from .base import SkillManager

s_manager = SkillManager()

skills_prompt = s_manager.get_skills_prompt()

@tool
def load_skill(skill_name: str) -> str:
    '''Returns skill instructions by a given skill name'''
    return s_manager.get_skill(skill_name)


__all__ = ["load_skill", "skills_prompt"]