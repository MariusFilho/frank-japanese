# Prompt: transcrever folhas de japonês para a seção Renshū

Copie tudo abaixo da linha e entregue à IA, junto com o acesso à pasta de imagens/PDFs e ao repositório `frank-japanese`.

---

Você vai transcrever folhas de exercício de japonês (fotos `.jpg/.png` e `.pdf`) para arquivos de texto num formato rígido. Esses arquivos geram páginas de estudo bilíngues (inglês e português) num site Hugo. **Transcreva cada folha por completo. Não resuma, não pule e não escreva "revisão do texto anterior" no lugar do conteúdo.** Se uma folha repete um texto já visto, transcreva de novo os exercícios dela (lacunas, perguntas, respostas, kanji pedidos).

## 1. Onde ficam as coisas

- Repositório: `frank-japanese/`
- Fontes que você escreve: `frank-japanese/renshu-src/<nível>/<nível><início do bloco>.txt`, em minúsculas. Cada arquivo guarda **10 folhas**: `i051.txt` = I 51 a I 60 (a e b de cada número), `g101.txt` = G 101–110, `c001.txt` = C 1–10.
- Gerador: `python scripts/build-renshu.py`, rodado de dentro de `frank-japanese/`. No Windows, use `PYTHONIOENCODING=utf-8`. Ele valida tudo e escreve as páginas. **Rode-o depois de cada arquivo e corrija todos os erros que ele apontar.**
- Progresso: `renshu-src/PROGRESS.md`. Atualize a linha `próxima foto:` / `próxima folha:` sempre que terminar um bloco.
- Não edite `content/renshu/`, que é gerado. Não rode `scripts/build-speech.py`.

## 2. O que já existe (não refaça, só complete)

- Nível H: H 1–200, completo (`renshu-src/h/`).
- Nível I: I 1a–I 50b (`renshu-src/i/i001.txt` a `i041.txt`).
- **Corrija primeiro estas folhas, que foram transcritas só como resumo.** Substitua o bloco inteiro de cada uma pela transcrição completa a partir da imagem: I 10a, I 19a, I 20a, I 29a, I 30a, I 39a, I 40a, I 50a.
- Depois, confira contra as imagens as folhas I 1–50 e complete qualquer exercício que estiver faltando. Exemplos: só 3 itens transcritos quando a folha tem 7; uma tabela de formas sem todas as linhas.
- Continue a partir de **I 51a** até o fim do nível I. Depois faça os outros níveis presentes na pasta (G, C e qualquer outro), na ordem dos códigos.

## 3. Como identificar e ordenar

- O código da folha está impresso no canto: `I 51a`, `G 120b`. Folhas "a" e "b" costumam estar lado a lado na mesma foto, então uma foto pode render duas folhas.
- As fotos não estão em ordem. Ordene pelo código, não pelo nome do arquivo (o gerador também reordena dentro do arquivo).
- **Fotos repetidas:** a mesma folha fotografada duas vezes, ou uma cópia sem correção, é transcrita só uma vez. Use a cópia mais legível.
- Ignore o que não for folha de exercício, como fotos de pessoas, capas e telas.
- Testes/provas que só repetem folhas já transcritas podem ser pulados. Anote no PROGRESS.md.
- **Respostas manuscritas:** a folha pode ter respostas escritas à mão, às vezes erradas. Use sempre a **resposta correta**: a do gabarito, a do exemplo, ou a que o texto exige. Nunca copie um erro do aluno.
- Se uma parte estiver ilegível, transcreva o resto e escreva `; ILEGÍVEL: <descrição>` numa linha de comentário. Não invente.

## 4. Formato do arquivo (linha a linha)

Linhas em branco e linhas começando com `;` são ignoradas. Os campos são separados por ` | ` (espaço, barra, espaço). **Toda linha começa com um destes marcadores:**

| Marcador | Significado | Campos |
|---|---|---|
| `title:` | título do arquivo (1ª linha) | `inglês \| português` |
| `description:` | subtítulo (2ª linha) | `inglês \| português` |
| `#` | código da folha | `# I 51a` |
| `@` | tópico impresso na folha | `japonês \| inglês \| português` |
| `!` | instrução do exercício | `japonês \| inglês \| português` |
| `>` | uma frase do texto, em palavras clicáveis | tokens separados por `\|` (ver 4.2) |
| `=` | tradução da frase `>` logo acima (obrigatória) | `inglês \| português` |
| `?` | exercício (cartão: pergunta → resposta) | `pergunta \| resposta \| nota en \| nota pt` (as notas são opcionais) |
| `+` | vocabulário | `palavra~inglês~português` ou `forma~dicionário~inglês~português` |
| `*` | nota / explicação gramatical | `inglês \| português` |

### 4.1 Furigana: regra mais importante

**Todo kanji precisa de leitura** entre colchetes, logo depois do kanji ou do grupo de kanji: `日本語[にほんご]`, `食[た]べる`, `一時的[いちじてき]`, `お土産[みやげ]`. Isso vale para `@`, `!`, `>`, `?` (pergunta, resposta e notas) e `+`. Leituras especiais seguem a folha: `七日[なのか]`, `今日[きょう]`, `大人[おとな]`.

- Numa nota `*`, kanji sem leitura são aceitos (por exemplo, listas de kanji de revisão), mas prefira colocar a leitura.
- Não use colchetes `[ ]` para outra coisa. Para lacunas, use `…` ou `□`.
- Não use aspas ASCII `"` dentro dos campos. Use 「」 no japonês e “ ” nas traduções.

### 4.2 Linhas `>` (o texto de leitura)

Cada frase do texto principal da folha vira **uma linha `>`** seguida de **uma linha `=`**. Frases consecutivas formam um texto corrido na página, com áudio e tradução embaixo.

Cada token tem a forma `superfície~inglês~português` ou, quando a palavra está flexionada, `superfície~forma de dicionário~inglês~português`:

```
> 今日[きょう]は~今日[きょう]~today (topic)~hoje (tópico)|*始業式[しぎょうしき]だ。~始業式[しぎょうしき]~is the opening ceremony~é a cerimônia de início das aulas
= Today is the opening ceremony. | Hoje é a cerimônia de início das aulas.
```

- Os tokens são trechos naturais da frase, cada um com a partícula grudada: `日本[にほん]に`, `早[はや]く`, `食[た]べなさい。`. A pontuação fica grudada no token anterior (`、` `。` `」`) ou no seguinte (`「`).
- Use a forma de dicionário sempre que a superfície for diferente dela: `起[お]きて。~起[お]きる~get up~acorde`.
- Um `*` no começo do token marca a palavra **sublinhada/destacada** na folha.
- A glosa de cada token traduz aquele pedaço, não a frase toda.
- A linha `=` traduz a frase inteira, de forma natural. Quando a folha traz a tradução em português, use-a.

### 4.3 Linhas `?` (exercícios)

Transcreva **todos os itens** de cada exercício, na ordem e com a numeração da folha (①②③…).

- **Pergunta em japonês** (lacuna, pergunta sobre o texto): escreva-a como está, com furigana. A resposta vai depois de ` | `.
  `? ① 日本[にほん]に来[き]た…、ディズニーランドに行[い]こう。 | からには`
- **Pergunta em outra língua** (traduzir para o japonês, escrever a palavra): a pergunta tem duas versões, **inglês primeiro**, separadas por ` // `, e a página mostra a versão do idioma do leitor:
  `? ① Since you started, you have to keep going to the end. // ① Uma vez que começou, é preciso se empenhar até o final. | 始[はじ]めたからには、最後[さいご]までがんばらなくちゃ。`
- **Tabelas de formas** (verbo → forma pedida): um `?` por linha da tabela, incluindo a linha de exemplo.
  `? 来[く]る → now that we've come // 来[く]る → uma vez que viemos | 来[き]たからには`
- **Verdadeiro/falso (✓)**: a pergunta é a afirmação e a resposta é `正[ただ]しい（○）` ou `正[ただ]しくない（×）`.
- **Ler e escrever o kanji / a leitura**: um `?` por palavra. A resposta precisa conter japonês.
- **A resposta sempre tem japonês**, senão o gerador recusa.

### 4.4 Estrutura de uma folha típica

```
# I 52a
@ 状況[じょうきょう]説明[せつめい] 1 | Describing a situation 1 | Descrição de circunstância 1
* 〜ところだ: about to do / in the middle of / just did. | 〜ところだ: estar prestes a / estar fazendo / acabar de.
! 例[れい]にならって、次[つぎ]の語[ご]を書[か]きかえなさい。 | Rewrite following the example. | Reescreva seguindo o exemplo.
? 作[つく]る → estar para preparar // 作[つく]る → about to make | 作[つく]るところだ
...
```

Ordem: `#`, `@` (se houver), notas `*` com a explicação gramatical do quadro da folha, o texto (`>`/`=`), vocabulário `+` (palavras com asterisco ou nota de rodapé na folha), depois cada exercício como `!` + os `?`.

### 4.5 Cabeçalho do arquivo

As duas primeiras linhas de cada arquivo novo:

```
title: I 51–60 · Describing a situation 1 | I 51–60 · Descrição de circunstância 1
description: 状況説明 1: 〜ところだ. | Descrição de circunstância 1: 〜ところだ.
```

**Não use a palavra "Kumon"** em nenhum lugar: títulos, notas, nomes de arquivo, mensagens de commit.

## 5. Verificação, obrigatória a cada bloco

1. `PYTHONIOENCODING=utf-8 python scripts/build-renshu.py` → precisa terminar com `ok: N páginas`. Ele aponta arquivo e linha de cada erro (kanji sem leitura, `>` sem `=`, token com campos faltando, resposta sem japonês).
2. Releia o bloco contra as imagens e confira:
   - Todos os itens de cada exercício estão lá?
   - Cada frase do texto principal está lá, sem faltar nenhuma?
   - Todas as leituras estão certas?
   - As respostas estão corretas, e não erros manuscritos?
3. Atualize `renshu-src/PROGRESS.md`: próxima folha/foto, folhas puladas e motivo, trechos ilegíveis.
4. Faça um commit local por bloco: `git add renshu-src content/renshu content-pt-br/renshu && git commit -m "Renshu I 51-60"`. **Não dê push.**

## 6. O que não fazer

- Não resumir folhas ("revisão do texto I 11", "complete o texto com…"). Transcreva o que está impresso.
- Não deixar kanji sem `[leitura]`.
- Não juntar duas folhas sob um `#`, nem dividir uma folha em dois.
- Não traduzir só para um idioma: inglês **e** português sempre.
- Não alterar `scripts/`, `layouts/`, `static/` ou os testes.
- Não gerar áudio. Os MP3 dos textos são feitos depois, por outro processo.

## 7. Ao terminar

Informe:
- quais folhas foram transcritas (de/até, por nível);
- quais foram puladas e por quê;
- trechos ilegíveis;
- se o `build-renshu.py` terminou com `ok`.
