"""Abre os arquivos exportados na aula 10 e imprime o que há dentro (conferência)."""
import sys

from openpyxl import load_workbook

sys.stdout.reconfigure(encoding='utf-8')
wb = load_workbook('originais/10/exportado.xlsx', data_only=True)
print('ABAS:', [ws.title for ws in wb.worksheets])
corr = [r for r in wb['Correntes'].iter_rows(values_only=True)]
print('Correntes:', corr[0][:4], '|', [r[0] for r in corr[1:]])
split = [r for r in corr if r[0] and r[0].startswith('splitter-1')]
assert [round(r[1], 2) for r in split] == [30.0, 70.0], split
txt = open('originais/10/exportado.csv', encoding='utf-8-sig').read()
secoes = [l for l in txt.split('\n') if l and ';' not in l]
print('CSV seções:', secoes, '| decimal com vírgula:', '1,4' in txt, '| separador ;:', txt.count(';') > 10)
print('OK exportação conferida')
