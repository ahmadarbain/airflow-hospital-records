from abc import ABC, abstractmethod

class DatabaseInterface(ABC):
    """Use Case Interface"""

    @abstractmethod
    async def connect(self) -> None:
        """Establish a connection to the database.
        
            Raises:
                NotImplementedError: If the method is not implemented."""
        raise NotImplementedError("This method should be overridden by subclasses.")
    
    @abstractmethod
    async def disconnect(self) -> None:
        """Close the connection to the database.
        
            Raises:
                NotImplementedError: If the method is not implemented."""
        raise NotImplementedError("This method should be overridden by subclasses.")
    
