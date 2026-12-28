from race.game_tasks import Evidence, GameTask
from race.question import Question
from race.review_page import page


def test_page_is_russian_and_escapes_text():
    task = GameTask(Question("x_01", "superseded", "Q", ["a.md"], "G", ["f"]), "programmer",
                    [Evidence("a.md", "List<int> & </script>")], "s", "Вопрос <b>?", "Ответ")
    html = page([task])
    assert '<html lang="ru">' in html and "Вопрос &lt;b&gt;?" in html
    assert "List&lt;int&gt; &amp; &lt;/script&gt;" in html and html.count("</script>") == 1
