"""The data folder as the platform's shared workspace (decisions 0013, 0014).

The agent's MCP tools and the API read and write the same files, laid out as data/README.md says:

- ``runs``: run folders, their job requests, reading notes and geometry spec (``Workspace``);
- ``status``: how far each run folder's job has got;
- ``files``: the images and output files in a run folder;
- ``inputs``: photos uploaded through the dashboard, saved with a ``SOURCES.md`` line.
"""

from .files import (
    ProposedFrame,
    ReviewSheet,
    RunFile,
    run_images,
    run_outputs,
    run_picks,
    run_review,
)
from .inputs import (
    SavedPhoto,
    UnsupportedPhotoError,
    UnsupportedVideoError,
    VideoTooLargeError,
    photo_suffix,
    save_frame,
    save_photo,
    save_video,
    video_suffix,
)
from .runs import (
    REFERENCE_FILE,
    SPEC_PARTS_FILE,
    SpecState,
    Workspace,
    WorkspaceError,
    default_data_dir,
    sha256_of,
)
from .status import (
    OPEN_STAGES,
    JobPhoto,
    JobStep,
    RequestRecord,
    RunStatus,
    list_runs,
    run_status,
)

__all__ = [
    "OPEN_STAGES",
    "REFERENCE_FILE",
    "SPEC_PARTS_FILE",
    "JobPhoto",
    "JobStep",
    "ProposedFrame",
    "RequestRecord",
    "ReviewSheet",
    "RunFile",
    "RunStatus",
    "SavedPhoto",
    "SpecState",
    "UnsupportedPhotoError",
    "UnsupportedVideoError",
    "VideoTooLargeError",
    "Workspace",
    "WorkspaceError",
    "default_data_dir",
    "list_runs",
    "photo_suffix",
    "run_images",
    "run_outputs",
    "run_picks",
    "run_review",
    "run_status",
    "save_frame",
    "save_photo",
    "save_video",
    "sha256_of",
    "video_suffix",
]
