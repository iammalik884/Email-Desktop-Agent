"""
Demo script for the Agentic Multi-RAG Pipeline.
Demonstrates query understanding, multi-strategy retrieval, reasoning, and answer generation.
"""

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.text import Text
from rich import print as rprint
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    from .data.sample_papers.sample_data import get_sample_papers
    from .pipeline import AgenticMultiRAGPipeline
except ImportError:
    from data.sample_papers.sample_data import get_sample_papers
    from pipeline import AgenticMultiRAGPipeline


def display_header(console: Console) -> None:
    """Display the application header panel."""
    header_text = Text()
    header_text.append("Agentic Multi-RAG Pipeline\n", style="bold cyan")
    header_text.append("Research Paper Analysis with Multi-Strategy Retrieval\n\n", style="dim")
    header_text.append("Agents: ", style="bold")
    header_text.append(
        "Query Understanding → Multimodal + Hierarchical + Adaptive + Graph Retrieval "
        "→ Reasoning → Answer Generation → Verification",
        style="green",
    )
    console.print(Panel(header_text, border_style="cyan", padding=(1, 2)))


def display_query_analysis(console: Console, qa) -> None:
    """Display query analysis results in a structured table."""
    if qa is None:
        console.print("[yellow]No query analysis available.[/yellow]")
        return

    console.print("\n[bold blue]Query Analysis[/bold blue]")

    table = Table(show_header=True, header_style="bold magenta", border_style="blue")
    table.add_column("Property", style="cyan", width=22)
    table.add_column("Value", style="white")

    complexity = getattr(qa, "complexity", "N/A") or "N/A"
    query_type = getattr(qa, "query_type", "N/A") or "N/A"
    entities = getattr(qa, "entities", []) or []
    keywords = getattr(qa, "keywords", []) or []
    strategies = getattr(qa, "recommended_strategies", []) or []

    table.add_row("Complexity", f"[bold]{complexity}[/bold]")
    table.add_row("Query Type", query_type)
    table.add_row("Entities", ", ".join(entities) if entities else "—")
    table.add_row("Keywords", ", ".join(keywords) if keywords else "—")
    table.add_row("Strategies", ", ".join(strategies) if strategies else "—")

    console.print(table)


def display_retrieval_results(console: Console, context_name: str, results) -> None:
    """Display top 3 retrieval results for a given context."""
    if not results:
        console.print(f"[yellow]No results for {context_name}.[/yellow]")
        return

    result_list = getattr(results, "results", results) if not isinstance(results, list) else results

    if not result_list:
        console.print(f"[yellow]No results for {context_name}.[/yellow]")
        return

    console.print(f"\n[bold blue]{context_name}[/bold blue] (top {min(3, len(result_list))} results)")

    table = Table(show_header=True, header_style="bold magenta", border_style="dim")
    table.add_column("#", style="dim", width=3)
    table.add_column("Source", style="cyan", width=28)
    table.add_column("Score", style="green", width=8)
    table.add_column("Content", style="white")

    for idx, result in enumerate(result_list[:3], start=1):
        if isinstance(result, dict):
            source = str(result.get("source", result.get("paper_id", result.get("id", "unknown"))))
            score_val = result.get("score", result.get("relevance_score", 0.0))
            content = str(result.get("content", result.get("text", result.get("chunk", ""))))
        else:
            source = str(getattr(result, "source", getattr(result, "paper_id", "unknown")))
            score_val = getattr(result, "score", getattr(result, "relevance_score", 0.0))
            content = str(getattr(result, "content", getattr(result, "text", "")))

        try:
            score_str = f"{float(score_val):.3f}"
        except (TypeError, ValueError):
            score_str = str(score_val)

        truncated = content[:100] + "..." if len(content) > 100 else content
        table.add_row(str(idx), source[:28], score_str, truncated)

    console.print(table)


def display_reasoning(console: Console, reasoning) -> None:
    """Display reasoning/synthesis results."""
    if reasoning is None:
        console.print("[yellow]No reasoning result available.[/yellow]")
        return

    console.print("\n[bold blue]Reasoning & Synthesis[/bold blue]")

    synthesized = getattr(reasoning, "synthesized_evidence", "") or ""
    key_findings = getattr(reasoning, "key_findings", []) or []
    confidence = getattr(reasoning, "confidence", getattr(reasoning, "confidence_score", 0.0)) or 0.0

    if synthesized:
        excerpt = synthesized[:500] + "..." if len(synthesized) > 500 else synthesized
        console.print(Panel(excerpt, title="Synthesized Evidence", border_style="green", padding=(0, 1)))

    if key_findings:
        console.print("\n[bold]Key Findings:[/bold]")
        for finding in key_findings:
            console.print(f"  [green]•[/green] {finding}")

    try:
        conf_float = float(confidence)
        bar_len = int(conf_float * 20)
        bar = "█" * bar_len + "░" * (20 - bar_len)
        console.print(f"\n[bold]Confidence:[/bold] [{bar}] {conf_float:.1%}")
    except (TypeError, ValueError):
        console.print(f"\n[bold]Confidence:[/bold] {confidence}")


def display_answer(console: Console, answer) -> None:
    """Display the generated answer with citations."""
    if answer is None:
        console.print("[yellow]No answer available.[/yellow]")
        return

    console.print("\n[bold blue]Generated Answer[/bold blue]")

    answer_text = getattr(answer, "answer_text", "") or ""
    citations = getattr(answer, "citations", []) or []
    confidence = getattr(answer, "confidence", 0.0) or 0.0

    if answer_text:
        console.print(Panel(answer_text, title="Answer", border_style="bright_green", padding=(1, 1)))

    if citations:
        console.print("\n[bold]Citations:[/bold]")
        cite_table = Table(show_header=True, header_style="bold", border_style="dim")
        cite_table.add_column("#", style="dim", width=3)
        cite_table.add_column("Source", style="cyan", width=30)
        cite_table.add_column("Detail", style="white")

        for i, cite in enumerate(citations[:5], start=1):
            if isinstance(cite, dict):
                src = str(cite.get("source", cite.get("paper_id", "unknown")))
                detail = str(cite.get("text", cite.get("excerpt", cite.get("section", ""))))
            else:
                src = str(getattr(cite, "source", "unknown"))
                detail = str(getattr(cite, "text", getattr(cite, "excerpt", "")))
            cite_table.add_row(str(i), src[:30], detail[:60] + ("..." if len(detail) > 60 else ""))

        console.print(cite_table)

    try:
        conf_float = float(confidence)
        console.print(f"\n[bold]Answer Confidence:[/bold] {conf_float:.1%}")
    except (TypeError, ValueError):
        console.print(f"\n[bold]Answer Confidence:[/bold] {confidence}")


def display_verification(console: Console, verif) -> None:
    """Display verification results."""
    if verif is None:
        console.print("[yellow]No verification result available.[/yellow]")
        return

    console.print("\n[bold blue]Verification[/bold blue]")

    is_verified = getattr(verif, "is_verified", getattr(verif, "verified", False))
    score = getattr(verif, "score", getattr(verif, "verification_score", 0.0)) or 0.0
    verified_claims = getattr(verif, "verified_claims", []) or []
    flagged_claims = getattr(verif, "flagged_claims", getattr(verif, "unverified_claims", [])) or []

    verified_icon = "[bold green]✓ VERIFIED[/bold green]" if is_verified else "[bold yellow]⚠ UNVERIFIED[/bold yellow]"
    console.print(f"  Status: {verified_icon}")

    try:
        score_float = float(score)
        console.print(f"  Score: {score_float:.1%}")
    except (TypeError, ValueError):
        console.print(f"  Score: {score}")

    console.print(f"  Verified Claims: [green]{len(verified_claims)}[/green]")
    if flagged_claims:
        console.print(f"  Flagged Claims: [yellow]{len(flagged_claims)}[/yellow]")
        for claim in flagged_claims[:2]:
            console.print(f"    [yellow]⚠[/yellow] {str(claim)[:80]}")


def main() -> None:
    console = Console()

    display_header(console)

    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        console.print(
            Panel(
                "[bold red]ANTHROPIC_API_KEY not set.[/bold red]\n"
                "Please export ANTHROPIC_API_KEY=<your-key> and re-run.",
                border_style="red",
            )
        )
        sys.exit(1)

    console.print("\n[bold]Initializing pipeline...[/bold]")
    pipeline = AgenticMultiRAGPipeline(api_key=api_key)

    sample_papers = get_sample_papers()
    console.print(f"[dim]Loaded {len(sample_papers)} sample papers.[/dim]")

    # Ingest documents with progress display
    console.print("\n[bold]Ingesting research papers...[/bold]")
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
        transient=True,
    ) as progress:
        task = progress.add_task("Indexing documents...", total=len(sample_papers))
        for paper in sample_papers:
            title = paper.get("title", paper.get("paper_id", "Unknown"))
            progress.update(task, description=f"Indexing: {title[:50]}...")
            time.sleep(0.1)  # brief pause for visual feedback
        pipeline.index_documents(sample_papers)
        progress.update(task, completed=len(sample_papers), description="Indexing complete.")

    console.print("[green]All papers ingested successfully.[/green]")

    queries = [
        "What is the attention mechanism in Transformer models?",
        "Compare BERT and GPT-4 architectures and their training approaches",
        "How do pre-training objectives in BERT differ from GPT, and what are the downstream task performance implications?",
    ]

    for q_idx, query in enumerate(queries, start=1):
        console.rule(f"[bold cyan]Query {q_idx} of {len(queries)}[/bold cyan]")
        console.print(Panel(f"[bold]{query}[/bold]", title="User Query", border_style="cyan"))

        start_time = time.time()

        try:
            with Progress(
                SpinnerColumn(),
                TextColumn("[progress.description]{task.description}"),
                console=console,
                transient=True,
            ) as progress:
                spin_task = progress.add_task("Running agentic pipeline...", total=None)
                result = pipeline.query(query)
                progress.update(spin_task, description="Done.")

            elapsed = time.time() - start_time

            # Display agent outputs step by step
            query_analysis = getattr(result, "query_analysis", None)
            display_query_analysis(console, query_analysis)

            multimodal_context = getattr(result, "multimodal_context", None)
            if multimodal_context is not None:
                display_retrieval_results(console, "Multimodal Retrieval", multimodal_context)

            hierarchical_context = getattr(result, "hierarchical_context", None)
            if hierarchical_context is not None:
                display_retrieval_results(console, "Hierarchical Retrieval", hierarchical_context)

            adaptive_context = getattr(result, "adaptive_context", None)
            if adaptive_context is not None:
                display_retrieval_results(console, "Adaptive Strategy Retrieval", adaptive_context)

            graph_context = getattr(result, "graph_context", None)
            if graph_context is not None:
                display_retrieval_results(console, "Graph Retrieval", graph_context)

            reasoning_result = getattr(result, "reasoning_result", None)
            display_reasoning(console, reasoning_result)

            answer = getattr(result, "answer", None)
            display_answer(console, answer)

            verification = getattr(result, "verification", None)
            display_verification(console, verification)

            console.print(f"\n[dim]Processing time: {elapsed:.2f}s[/dim]")

        except Exception as exc:
            elapsed = time.time() - start_time
            console.print(
                Panel(
                    f"[bold red]Pipeline error:[/bold red] {exc}\n\n"
                    f"[dim]Elapsed: {elapsed:.2f}s[/dim]",
                    title="Error",
                    border_style="red",
                )
            )

    console.rule("[bold cyan]Demo Complete[/bold cyan]")
    console.print("\n[bold green]All queries processed.[/bold green]\n")


if __name__ == "__main__":
    main()
