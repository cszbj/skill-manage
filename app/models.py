'''数据模型 - 所有 Pydantic 模型定义'''

from typing import Any, Dict, List, Optional
from pydantic import BaseModel


class AgentRunRequest(BaseModel):
    prompt: str
    system_prompt: Optional[str] = None
    context: Optional[Dict[str, Any]] = None


class ExecuteSkillRequest(BaseModel):
    skill_name: str
    parameters: Dict[str, Any]
    context: Optional[Dict[str, Any]] = None
    timeout: Optional[int] = None


class ParameterDef(BaseModel):
    name: str
    type: str = "string"
    required: bool = False
    description: str = ""
    default: Optional[str] = None
    enum: Optional[List[str]] = None


class PermissionDef(BaseModel):
    resource: str
    actions: List[str] = []


class CreateSkillRequest(BaseModel):
    name: str
    version: str = "1.0.0"
    description: str
    author: Optional[str] = None
    timeout: int = 30
    tools: List[Dict[str, Any]] = []
    parameters: List[ParameterDef] = []
    permissions: List[PermissionDef] = []
    license: Optional[str] = "Proprietary"
    documentation: str = ""


class ImportSkillRequest(BaseModel):
    source_path: str
    new_name: Optional[str] = None


class ClaudeSkillInfo(BaseModel):
    '''Claude Code 技能目录中的技能信息'''
    name: str
    path: str
    has_skill_yaml: bool
    description: Optional[str] = None
    author: Optional[str] = None
    version: Optional[str] = None


class ImportSkillUploadRequest(BaseModel):
    '''通过上传导入技能的请求模型'''
    new_name: Optional[str] = None
