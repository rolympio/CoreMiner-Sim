"""OPEX de pessoal: postos de trabalho, cobertura de turnos/folgas, salário e encargos.

Nenhum valor é embutido: salário, encargos, meses pagos e fator de cobertura vêm do usuário
com fonte e data-base. Cobertura = pessoas necessárias por posto (turnos, folgas, férias).
"""

from pydantic import BaseModel, ConfigDict, Field


class Position(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)

    role: str = Field(min_length=1)
    posts: float = Field(gt=0)  # postos ocupados ao mesmo tempo
    staff_per_post: float = Field(ge=1)  # cobertura: pessoas por posto (turnos, folgas, férias)
    monthly_salary: float = Field(gt=0)
    months_paid_per_year: float = Field(gt=0)  # ex.: 12 mais gratificações, por escolha do usuário
    charges_rate: float = Field(ge=0)  # encargos sobre o salário pago no ano
    monthly_benefits: float = Field(default=0.0, ge=0)  # por pessoa, 12 meses
    currency: str = Field(min_length=3, max_length=3)
    source: str = Field(min_length=1)  # ex.: acordo coletivo, CAGED, tabela interna
    base_date: str = Field(pattern=r"^\d{4}-\d{2}(-\d{2})?$")

    @property
    def headcount(self) -> float:
        return self.posts * self.staff_per_post

    @property
    def annual_cost(self) -> float:
        per_head = (
            self.monthly_salary * self.months_paid_per_year * (1 + self.charges_rate)
            + self.monthly_benefits * 12
        )
        return self.headcount * per_head
