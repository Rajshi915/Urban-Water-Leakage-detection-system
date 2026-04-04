import torch
import torch.nn as nn
import torch.nn.functional as F
import numpy as np

from config import GNN_HIDDEN_DIM, GNN_EPOCHS, GNN_LEARNING_RATE, GNN_MODEL_PATH

try:
    from torch_geometric.nn import GCNConv, global_mean_pool
    from torch_geometric.data import Data, DataLoader as PyGDataLoader
    HAS_PYG = True
except ImportError:
    HAS_PYG = False
    print("Warning: torch-geometric not installed. GNN features disabled.")
    print("Install: pip install torch-geometric")


class GNNLeakDetector(nn.Module):

    def __init__(self, n_features: int, hidden_dim: int = None):
        super().__init__()

        if not HAS_PYG:
            raise ImportError("torch-geometric required. Install: pip install torch-geometric")

        self.hidden_dim = hidden_dim or GNN_HIDDEN_DIM

        self.conv1 = GCNConv(n_features, self.hidden_dim)
        self.conv2 = GCNConv(self.hidden_dim, self.hidden_dim)
        self.conv3 = GCNConv(self.hidden_dim, self.hidden_dim // 2)

        self.classifier = nn.Sequential(
            nn.Linear(self.hidden_dim // 2, 16),
            nn.ReLU(),
            nn.Dropout(0.3),
            nn.Linear(16, 1),
            nn.Sigmoid(),
        )

    def forward(self, data):
        x, edge_index = data.x, data.edge_index

        x = F.relu(self.conv1(x, edge_index))
        x = F.dropout(x, p=0.3, training=self.training)

        x = F.relu(self.conv2(x, edge_index))
        x = F.dropout(x, p=0.3, training=self.training)

        x = F.relu(self.conv3(x, edge_index))

        out = self.classifier(x)

        return out


def build_graph_data(
    node_features: np.ndarray,
    edge_index: np.ndarray,
    node_labels: np.ndarray = None,
) -> "Data":
    if not HAS_PYG:
        raise ImportError("torch-geometric required")

    x = torch.FloatTensor(node_features)
    ei = torch.LongTensor(edge_index)

    data = Data(x=x, edge_index=ei)

    if node_labels is not None:
        data.y = torch.FloatTensor(node_labels).unsqueeze(1)

    return data


def networkx_to_edge_index(G) -> np.ndarray:
    node_list = list(G.nodes())
    node_to_idx = {name: i for i, name in enumerate(node_list)}

    edges = []
    for u, v in G.edges():
        edges.append([node_to_idx[u], node_to_idx[v]])
        edges.append([node_to_idx[v], node_to_idx[u]])

    if not edges:
        return np.zeros((2, 0), dtype=int)

    edge_index = np.array(edges).T
    return edge_index


def train_gnn(
    train_data_list: list,
    n_features: int,
    epochs: int = None,
    lr: float = None,
    save_path: str = None,
) -> "GNNLeakDetector":
    if not HAS_PYG:
        raise ImportError("torch-geometric required")

    epochs = epochs or GNN_EPOCHS
    lr = lr or GNN_LEARNING_RATE
    save_path = save_path or GNN_MODEL_PATH

    model = GNNLeakDetector(n_features)
    optimizer = torch.optim.Adam(model.parameters(), lr=lr)
    criterion = nn.BCELoss()

    print(f"Training GNN on {len(train_data_list)} graph snapshots...")

    model.train()
    for epoch in range(epochs):
        total_loss = 0

        for data in train_data_list:
            if data.y is None:
                continue

            optimizer.zero_grad()
            out = model(data)
            loss = criterion(out, data.y)
            loss.backward()
            optimizer.step()

            total_loss += loss.item()

        avg_loss = total_loss / max(len(train_data_list), 1)

        if (epoch + 1) % 20 == 0 or epoch == 0:
            print(f"  Epoch {epoch + 1}/{epochs} - Loss: {avg_loss:.6f}")

    torch.save({
        "model_state_dict": model.state_dict(),
        "n_features": n_features,
        "hidden_dim": model.hidden_dim,
    }, save_path)
    print(f"GNN Detector saved to {save_path}")

    return model


def load_gnn_model(path: str = None) -> "GNNLeakDetector":
    path = path or GNN_MODEL_PATH

    checkpoint = torch.load(path, map_location="cpu", weights_only=False)

    model = GNNLeakDetector(
        n_features=checkpoint["n_features"],
        hidden_dim=checkpoint["hidden_dim"],
    )
    model.load_state_dict(checkpoint["model_state_dict"])
    model.eval()

    return model


def predict_leak_locations(
    model: "GNNLeakDetector",
    node_features: np.ndarray,
    edge_index: np.ndarray,
    node_names: list,
    threshold: float = 0.5,
) -> list:
    data = build_graph_data(node_features, edge_index)

    model.eval()
    with torch.no_grad():
        probs = model(data).squeeze().numpy()

    results = []
    for i, (name, prob) in enumerate(zip(node_names, probs)):
        results.append({
            "node": name,
            "leak_probability": round(float(prob), 4),
            "is_leak": bool(prob > threshold),
        })

    results.sort(key=lambda r: r["leak_probability"], reverse=True)
    return results


if __name__ == "__main__":
    if HAS_PYG:
        print("Testing GNN Leak Detector...")

        n_nodes, n_features = 10, 5
        model = GNNLeakDetector(n_features, hidden_dim=16)

        x = torch.randn(n_nodes, n_features)
        edge_index = torch.tensor([
            [0, 1, 2, 3, 4, 5, 6, 7, 8, 1, 2, 3, 4, 5, 6, 7, 8, 9],
            [1, 2, 3, 4, 5, 6, 7, 8, 9, 0, 1, 2, 3, 4, 5, 6, 7, 8],
        ])
        data = Data(x=x, edge_index=edge_index)

        out = model(data)
        print(f"Input: {n_nodes} nodes, {n_features} features")
        print(f"Output: {out.shape} (per-node leak probabilities)")
        print(f"Predictions: {out.squeeze().detach().numpy()}")
    else:
        print("PyTorch Geometric not installed. Skipping GNN test.")
