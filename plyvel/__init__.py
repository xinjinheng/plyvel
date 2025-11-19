"""
Plyvel, a fast and feature-rich Python interface to LevelDB.
"""

# Only import the symbols that are part of the public API
from ._plyvel import (  # noqa
    __leveldb_version__,
    DB,
    repair_db,
    destroy_db,
    Error,
    IOError,
    CorruptionError,
    IteratorInvalidError,
)

from ._version import __version__  # noqa

# Distributed transaction and MVCC support
from .lock import LockManager, LockType  # noqa
from .transaction_log import TransactionLog  # noqa
from .transaction import (  # noqa
    TransactionStatus,
    IsolationLevel,
    MVCCManager,
    encode_key,
    decode_key
)

from .distributed import (  # noqa
    TransactionCoordinator,
    TransactionParticipant,
    DistributedDB
)
