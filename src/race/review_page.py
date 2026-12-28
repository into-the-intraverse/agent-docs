"""A Russian page on which a person checks the expected answers."""
from html import escape

from race.game_tasks import GameTask

KINDS = {"superseded": "Что действует сейчас", "complete_list": "Полный список",
         "already_tried": "Уже пробовали?", "why_linked": "Причины и связи"}
HEAD = """<!doctype html>
<html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Проверка эталонных ответов</title><style>
:root{color-scheme:light dark;--line:light-dark(#d5d8dc,#3b4047);--soft:light-dark(#f3f4f6,#23272d)}
body{font:17px/1.5 system-ui,sans-serif;max-width:780px;margin:0 auto;padding:24px 16px 110px;
background:light-dark(#fff,#17191d);color:light-dark(#1c1f23,#e6e8eb)}
section{border-top:1px solid var(--line);padding:24px 0}h2{font-size:19px;margin:4px 0 12px}
.kind{font-size:14px;opacity:.75}blockquote{margin:8px 0;padding:8px 12px;background:var(--soft);font-size:15px;
overflow-wrap:anywhere}cite{display:block;font-size:13px;opacity:.75;font-style:normal}
label{display:inline-block;margin:12px 16px 4px 0;cursor:pointer}textarea{width:100%;box-sizing:border-box;font:inherit}
footer{position:fixed;inset:auto 0 0 0;background:var(--soft);border-top:1px solid var(--line);padding:12px 16px;
display:flex;gap:16px;align-items:center;justify-content:center}button{font:inherit;padding:6px 16px}
</style></head><body>
<h1>Проверка эталонных ответов</h1>
<p>Это вопросы по документации игры Space Station 14. Отметь, верен ли ответ, если судить по цитатам.
Цитаты оставлены на английском, как в исходнике. Отметки сохраняются в браузере.
В конце нажми «Скопировать результат» и вставь его в чат.</p>
"""
TAIL = """<footer><span id="count"></span><button id="copy">Скопировать результат</button></footer>
<script>
const KEY='race-ss14-review',saved=JSON.parse(localStorage.getItem(KEY)||'{}'),all=[...document.querySelectorAll('section')];
const count=()=>document.getElementById('count').textContent=
 'Проверено '+all.filter(s=>saved[s.id]?.mark).length+' из '+all.length;
for(const s of all){const v=saved[s.id]||{},t=s.querySelector('textarea');t.value=v.note||'';
 for(const r of s.querySelectorAll('input'))r.checked=r.value===v.mark;
 s.addEventListener('input',()=>{saved[s.id]={mark:s.querySelector('input:checked')?.value||'',note:t.value};
  localStorage.setItem(KEY,JSON.stringify(saved));count()})}
count();
document.getElementById('copy').onclick=async e=>{
 const text=all.map(s=>{const v=saved[s.id]||{};return s.id+': '+(v.mark||'нет отметки')+(v.note?' | '+v.note:'')}).join('\\n');
 try{await navigator.clipboard.writeText(text)}catch{const a=document.createElement('textarea');a.value=text;
  document.body.append(a);a.select();document.execCommand('copy');a.remove()}
 e.target.textContent='Скопировано'};
</script></body></html>
"""


def _section(number: int, task: GameTask) -> str:
    quotes = "".join(f"<blockquote>{escape(e.quote)}<cite>{escape(e.file)}</cite></blockquote>" for e in task.evidence)
    marks = "".join(f'<label><input type="radio" name="{task.asked.id}" value="{m}"> {m}</label>'
                    for m in ("верно", "неверно", "не уверен"))
    return (f'<section id="{escape(task.asked.id)}"><div class="kind">{number}. {KINDS[task.asked.type]}</div>'
            f"<h2>{escape(task.question_ru)}</h2><p><b>Ответ:</b> {escape(task.gold_ru)}</p>"
            f"<details open><summary>Цитаты</summary>{quotes}</details>{marks}"
            f'<textarea rows="2" aria-label="Комментарий" placeholder="Комментарий, если что-то не так"></textarea></section>')


def page(tasks: list[GameTask]) -> str:
    return HEAD + "\n".join(_section(n, t) for n, t in enumerate(tasks, 1)) + TAIL
