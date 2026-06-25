"""写作管线 LangGraph 图定义"""

from engine.graph.states import (
    WriterState,
    PlotDesignState,
    DocGateResult,
    ContextLayers,
    ReviewResult,
    Outline,
    Storyline,
    Foreshadow,
    BeatAllocation,
)
from engine.graph.checkpoint import create_checkpointer, thread_config
from engine.graph.supervisor import (
    WritingSupervisor,
    WritingRequest,
    WritingResponse,
    get_supervisor,
    route_request,
)
from engine.graph.subculture_importer import (
    SubcultureWorldImporter,
    create_novel_with_subculture,
)
from engine.graph.plot_design_graph import (
    build_plot_design_graph,
    compile_plot_design_graph,
    register_plot_design,
    run_plot_design,
    resume_plot_design,
)
from engine.graph.chapter_writing_graph import (
    build_chapter_writing_graph,
    compile_chapter_writing_graph,
    register_chapter_writing,
    run_chapter_writing,
)

# 兼容旧名
register_to_supervisor = register_plot_design

__all__ = [
    # States
    "WriterState",
    "PlotDesignState",
    "DocGateResult",
    "ContextLayers",
    "ReviewResult",
    "Outline",
    "Storyline",
    "Foreshadow",
    "BeatAllocation",
    # Checkpoint
    "create_checkpointer",
    "thread_config",
    # Supervisor
    "WritingSupervisor",
    "WritingRequest",
    "WritingResponse",
    "get_supervisor",
    "route_request",
    # Importer
    "SubcultureWorldImporter",
    "create_novel_with_subculture",
    # PlotDesignGraph
    "build_plot_design_graph",
    "compile_plot_design_graph",
    "run_plot_design",
    "resume_plot_design",
    # ChapterWritingGraph
    "build_chapter_writing_graph",
    "compile_chapter_writing_graph",
    "run_chapter_writing",
]
