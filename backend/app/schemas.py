from pydantic import BaseModel, Field


class Link(BaseModel):
    label: str
    url: str


class Contact(BaseModel):
    email: str | None = None
    phone: str | None = None
    location: str | None = None
    links: list[Link] = Field(default_factory=list)


class Education(BaseModel):
    institution: str
    degree: str | None = None
    duration: str | None = None
    score: str | None = None


class Experience(BaseModel):
    role: str
    company: str | None = None
    duration: str | None = None
    highlights: list[str] = Field(default_factory=list)


class SkillGroup(BaseModel):
    category: str
    items: list[str]


class Project(BaseModel):
    name: str
    description: str | None = None
    tech: list[str] = Field(default_factory=list)
    url: str | None = None


class ResumeProfile(BaseModel):
    is_resume: bool
    name: str | None = None
    headline: str | None = None
    about: str | None = None
    contact: Contact = Field(default_factory=Contact)
    education: list[Education] = Field(default_factory=list)
    experience: list[Experience] = Field(default_factory=list)
    skills: list[SkillGroup] = Field(default_factory=list)
    projects: list[Project] = Field(default_factory=list)
    certifications: list[str] = Field(default_factory=list)
    achievements: list[str] = Field(default_factory=list)
