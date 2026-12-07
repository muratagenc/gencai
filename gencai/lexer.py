# Copyright 2026 Murat A. Genc. Apache-2.0.
"""Lossless trivia-preserving lexer for gencai 0.1 (D-024).

Every character of the input source is represented in `TokenStream.tokens` so
`"".join(t.text for t in stream.tokens) == source` always holds byte-for-byte.
Synthetic `INDENT`, `DEDENT`, and `EOF` tokens carry empty text (`""`).
"""
from __future__ import annotations

from dataclasses import dataclass

from gencai.diagnostics import Diagnostic, GencaiError, Fix, Span, TextEdit

KEYWORDS: frozenset[str] = frozenset({
    "let", "var", "fn", "record", "if", "else", "while", "for", "in",
    "return", "use", "as", "true", "false", "and", "or", "not", "div", "mod",
})

# SPEC §4: reserved in 0.1 (use emits E001).
RESERVED_WORDS: frozenset[str] = frozenset({
    "uses", "effect", "owned", "unsafe", "ensures", "requires",
    "mode", "match", "type", "quantum",
})

# SPEC §4: phrase label words reserved in 0.1 for 0.2 (`of` is active after `%` in 0.1).
RESERVED_LABELS: frozenset[str] = frozenset({
    "of", "to", "from", "at", "by", "with", "into", "over", "per",
})

CURRENCY_CHARS: dict[str, str] = {
    "$": "USD",
    "€": "EUR",
    "£": "GBP",
    "¥": "JPY",
}


@dataclass(frozen=True)
class Token:
    kind: str
    text: str
    index: int
    line: int          # 1-based
    col: int           # 1-based
    end_line: int      # 1-based
    end_col: int       # 1-based, exclusive
    is_trivia: bool = False

    def span(self, file: str, label: str = "") -> Span:
        return Span(
            file=file,
            line=self.line,
            col=self.col,
            end_line=self.end_line,
            end_col=self.end_col,
            label=label,
        )


@dataclass(frozen=True)
class TokenStream:
    file: str
    source: str
    tokens: list[Token]
    significant: list[Token]

    def reconstruct(self) -> str:
        """Byte-exact source reconstruction from the flat token stream (D-024)."""
        return "".join(t.text for t in self.tokens)


def lex(
    source: str,
    file: str = "<input>",
    *,
    start_line: int = 1,
    start_col: int = 1,
    track_indent: bool = True,
) -> TokenStream:
    """Lex `source` into a lossless TokenStream. Raises GencaiError on lexical errors."""
    tokens: list[Token] = []
    significant: list[Token] = []
    errors: list[Diagnostic] = []

    n = len(source)
    i = 0
    line = start_line
    col = start_col
    bracket_depth = 0
    indent_stack: list[int] = [0]
    at_line_start = track_indent

    def emit(kind: str, text: str, sline: int, scol: int, eline: int, ecol: int, is_trivia: bool = False) -> Token:
        tok = Token(
            kind=kind,
            text=text,
            index=len(tokens),
            line=sline,
            col=scol,
            end_line=eline,
            end_col=ecol,
            is_trivia=is_trivia,
        )
        tokens.append(tok)
        if not is_trivia:
            significant.append(tok)
        return tok

    def add_error(
        code: str,
        message: str,
        sline: int,
        scol: int,
        eline: int,
        ecol: int,
        notes: list[str] | None = None,
        fixes: list[Fix] | None = None,
    ) -> None:
        errors.append(Diagnostic(
            code=code,
            message=message,
            spans=[Span(file=file, line=sline, col=scol, end_line=eline, end_col=max(scol + 1, ecol))],
            notes=notes or [],
            fixes=fixes or [],
        ))

    while i < n:
        # Handle indentation at the start of a logical line.
        if at_line_start and bracket_depth == 0:
            ws_start = i
            ws_col = col
            has_tab = False
            spaces = 0
            while i < n and source[i] in (" ", "\t"):
                if source[i] == "\t":
                    has_tab = True
                    spaces += 4
                else:
                    spaces += 1
                i += 1
                col += 1
            ws_text = source[ws_start:i]
            if ws_text:
                emit("WS", ws_text, line, ws_col, line, col, is_trivia=True)

            # Blank line or comment-only line: preserve trivia, do not change indentation.
            if i >= n:
                at_line_start = False
                break
            if source[i] == "\n" or (source[i] == "\r" and i + 1 < n and source[i + 1] == "\n") or source[i] == "\r":
                nl_start = i
                nl_col = col
                if source[i] == "\r" and i + 1 < n and source[i + 1] == "\n":
                    i += 2
                else:
                    i += 1
                emit("WS_NEWLINE", source[nl_start:i], line, nl_col, line, nl_col + (i - nl_start), is_trivia=True)
                line += 1
                col = 1
                continue
            if source[i] == "#":
                c_start = i
                c_col = col
                while i < n and source[i] not in ("\n", "\r"):
                    i += 1
                    col += 1
                emit("COMMENT", source[c_start:i], line, c_col, line, col, is_trivia=True)
                if i < n:
                    nl_start = i
                    nl_col = col
                    if source[i] == "\r" and i + 1 < n and source[i + 1] == "\n":
                        i += 2
                    else:
                        i += 1
                    emit("WS_NEWLINE", source[nl_start:i], line, nl_col, line, nl_col + (i - nl_start), is_trivia=True)
                    line += 1
                    col = 1
                continue

            if has_tab:
                fixed_ws = ws_text.replace("\t", "    ")
                add_error(
                    code="E002",
                    message="Tab character used for indentation; use 4 spaces instead.",
                    sline=line,
                    scol=ws_col,
                    eline=line,
                    ecol=col,
                    notes=["gencai uses spaces (4 per level) so blocks look the same in every editor."],
                    fixes=[Fix(
                        title="Replace leading tabs with 4 spaces",
                        applicability="MachineApplicable",
                        edits=[TextEdit(file=file, line=line, col=ws_col, end_line=line, end_col=col, replacement=fixed_ws)],
                        display="replace tabs with 4 spaces",
                    )],
                )

            at_line_start = False
            if spaces > indent_stack[-1]:
                indent_stack.append(spaces)
                emit("INDENT", "", line, col, line, col, is_trivia=False)
            elif spaces < indent_stack[-1]:
                while len(indent_stack) > 1 and spaces < indent_stack[-1]:
                    indent_stack.pop()
                    emit("DEDENT", "", line, col, line, col, is_trivia=False)
                if spaces != indent_stack[-1]:
                    add_error(
                        code="E007",
                        message="This line's indentation does not match any outer block.",
                        sline=line,
                        scol=1,
                        eline=line,
                        ecol=max(2, col),
                        notes=["Line up each block with the spaces used by an enclosing block."],
                        fixes=[Fix(
                            title="Align indentation with the enclosing block",
                            applicability="MaybeIncorrect",
                            edits=[TextEdit(file=file, line=line, col=1, end_line=line, end_col=col, replacement=" " * indent_stack[-1])],
                            display=f"indent with {indent_stack[-1]} spaces",
                        )],
                    )
            continue

        ch = source[i]

        # Horizontal whitespace
        if ch in (" ", "\t"):
            ws_start = i
            ws_col = col
            while i < n and source[i] in (" ", "\t"):
                i += 1
                col += 1
            emit("WS", source[ws_start:i], line, ws_col, line, col, is_trivia=True)
            continue

        # Comment
        if ch == "#":
            c_start = i
            c_col = col
            while i < n and source[i] not in ("\n", "\r"):
                i += 1
                col += 1
            emit("COMMENT", source[c_start:i], line, c_col, line, col, is_trivia=True)
            continue

        # Newline
        if ch in ("\n", "\r"):
            nl_start = i
            nl_col = col
            if ch == "\r" and i + 1 < n and source[i + 1] == "\n":
                i += 2
            else:
                i += 1
            nl_text = source[nl_start:i]
            if bracket_depth > 0 or not track_indent:
                emit("WS_NEWLINE", nl_text, line, nl_col, line, nl_col + len(nl_text), is_trivia=True)
            else:
                emit("NEWLINE", nl_text, line, nl_col, line, nl_col + len(nl_text), is_trivia=False)
                at_line_start = True
            line += 1
            col = 1
            continue

        # String literal with optional {expr} interpolation
        if ch == '"':
            s_start = i
            s_line = line
            s_col = col
            i += 1
            col += 1
            brace_depth = 0
            closed = False
            while i < n:
                c = source[i]
                if c in ("\n", "\r"):
                    break
                if c == "\\" and i + 1 < n and source[i + 1] not in ("\n", "\r"):
                    i += 2
                    col += 2
                    continue
                if c == "{":
                    brace_depth += 1
                    i += 1
                    col += 1
                    continue
                if c == "}" and brace_depth > 0:
                    brace_depth -= 1
                    i += 1
                    col += 1
                    continue
                if c == '"' and brace_depth == 0:
                    i += 1
                    col += 1
                    closed = True
                    break
                i += 1
                col += 1
            raw = source[s_start:i]
            emit("STRING", raw, s_line, s_col, line, col, is_trivia=False)
            if not closed:
                add_error(
                    code="E008",
                    message="This text starts with `\"` but is never closed on the same line.",
                    sline=s_line,
                    scol=s_col,
                    eline=line,
                    ecol=col,
                    fixes=[Fix(
                        title='Add a closing `"` at the end of the text',
                        applicability="HasPlaceholders",
                        display=f'{raw}"',
                    )],
                )
            continue

        # Money literal: $19.99, $200, €5, etc.
        if ch in CURRENCY_CHARS:
            m_start = i
            m_col = col
            i += 1
            col += 1
            d_start = i
            while i < n and source[i].isdigit():
                i += 1
                col += 1
            bad_money = (i == d_start)
            if not bad_money and i < n and source[i] == "." and not (i + 1 < n and source[i + 1] == "."):
                i += 1
                col += 1
                f_start = i
                while i < n and source[i].isdigit():
                    i += 1
                    col += 1
                if i == f_start:
                    bad_money = True
            raw = source[m_start:i]
            emit("MONEY", raw, line, m_col, line, col, is_trivia=False)
            if bad_money:
                add_error(
                    code="E009",
                    message=f"Incomplete money value `{raw}`; put digits right after `{ch}`.",
                    sline=line,
                    scol=m_col,
                    eline=line,
                    ecol=col,
                    fixes=[Fix(
                        title="Write digits after the currency symbol",
                        applicability="HasPlaceholders",
                        display=f"{ch}10.00",
                    )],
                )
            continue

        # Integer or Float literal (being careful not to eat `..` range operator)
        if ch.isdigit():
            num_start = i
            num_col = col
            while i < n and source[i].isdigit():
                i += 1
                col += 1
            kind = "INT"
            if i < n and source[i] == "." and not (i + 1 < n and source[i + 1] == "."):
                if i + 1 < n and source[i + 1].isdigit():
                    kind = "FLOAT"
                    i += 1
                    col += 1
                    while i < n and source[i].isdigit():
                        i += 1
                        col += 1
                else:
                    # e.g. `12.` followed by space or newline
                    kind = "FLOAT"
                    i += 1
                    col += 1
                    raw = source[num_start:i]
                    emit(kind, raw, line, num_col, line, col, is_trivia=False)
                    add_error(
                        code="E009",
                        message=f"Number `{raw}` needs at least one digit after the decimal point.",
                        sline=line,
                        scol=num_col,
                        eline=line,
                        ecol=col,
                        fixes=[Fix(
                            title="Add `.0` after the decimal point",
                            applicability="MachineApplicable",
                            edits=[TextEdit(file=file, line=line, col=num_col, end_line=line, end_col=col, replacement=raw + "0")],
                            display=raw + "0",
                        )],
                    )
                    continue
            emit(kind, source[num_start:i], line, num_col, line, col, is_trivia=False)
            continue

        # Identifier or keyword
        if ch.isalpha() or ch == "_":
            id_start = i
            id_col = col
            while i < n and (source[i].isalnum() or source[i] == "_"):
                i += 1
                col += 1
            word = source[id_start:i]
            if word in KEYWORDS:
                kind = f"KW_{word.upper()}"
            elif word in RESERVED_WORDS:
                kind = "RESERVED"
            elif word in RESERVED_LABELS:
                kind = "RESERVED_LABEL"
            else:
                kind = "IDENT"
            emit(kind, word, line, id_col, line, col, is_trivia=False)
            continue

        # Multi-character operators & punctuation
        three = source[i:i + 3]
        if three == "..<":
            emit("DOTDOTLT", three, line, col, line, col + 3, is_trivia=False)
            i += 3
            col += 3
            continue

        two = source[i:i + 2]
        two_ops = {
            "..": "DOTDOT",
            "==": "EQEQ",
            "!=": "BANGEQ",
            "<=": "LTEQ",
            ">=": "GTEQ",
            "->": "ARROW",
            "//": "SLASHSLASH",
        }
        if two in two_ops:
            emit(two_ops[two], two, line, col, line, col + 2, is_trivia=False)
            i += 2
            col += 2
            continue

        single_ops = {
            "+": "PLUS",
            "-": "MINUS",
            "*": "STAR",
            "/": "SLASH",
            "%": "PERCENT",
            "=": "EQ",
            "<": "LT",
            ">": "GT",
            "(": "LPAREN",
            ")": "RPAREN",
            "[": "LBRACKET",
            "]": "RBRACKET",
            ",": "COMMA",
            ".": "DOT",
            ":": "COLON",
        }
        if ch in single_ops:
            if ch in ("(", "["):
                bracket_depth += 1
            elif ch in (")", "]") and bracket_depth > 0:
                bracket_depth -= 1
            emit(single_ops[ch], ch, line, col, line, col + 1, is_trivia=False)
            i += 1
            col += 1
            continue

        # Unknown character
        bad_col = col
        i += 1
        col += 1
        emit("UNKNOWN", ch, line, bad_col, line, col, is_trivia=False)
        add_error(
            code="E006",
            message=f"Unexpected character `{ch}`.",
            sline=line,
            scol=bad_col,
            eline=line,
            ecol=col,
            fixes=[Fix(
                title=f"Remove `{ch}`",
                applicability="MaybeIncorrect",
                edits=[TextEdit(file=file, line=line, col=bad_col, end_line=line, end_col=col, replacement="")],
                display=f"remove `{ch}`",
            )],
        )

    # Close remaining open indentation blocks at EOF.
    if track_indent:
        if significant and significant[-1].kind not in ("NEWLINE", "DEDENT", "INDENT"):
            emit("NEWLINE", "", line, col, line, col, is_trivia=False)
        while len(indent_stack) > 1:
            indent_stack.pop()
            emit("DEDENT", "", line, col, line, col, is_trivia=False)
    emit("EOF", "", line, col, line, col, is_trivia=False)

    if errors:
        raise GencaiError(errors)

    return TokenStream(file=file, source=source, tokens=tokens, significant=significant)
