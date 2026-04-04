import torch
import torch.nn as nn
import numpy as np
from config import LSTM_HIDDEN_DIM, LSTM_NUM_LAYERS, LSTM_SEQUENCE_LEN, LSTM_MODEL_PATH


class LSTMAutoencoder(nn.Module):

    def __init__(self, n_features: int, hidden_dim: int = None, num_layers: int = None):
        super().__init__()

        self.n_features = n_features
        self.hidden_dim = hidden_dim or LSTM_HIDDEN_DIM
        self.num_layers = num_layers or LSTM_NUM_LAYERS

        self.encoder = nn.LSTM(
            input_size=n_features,
            hidden_size=self.hidden_dim,
            num_layers=self.num_layers,
            batch_first=True,
            dropout=0.2 if self.num_layers > 1 else 0,
        )

        self.decoder = nn.LSTM(
            input_size=self.hidden_dim,
            hidden_size=self.hidden_dim,
            num_layers=self.num_layers,
            batch_first=True,
            dropout=0.2 if self.num_layers > 1 else 0,
        )

        self.output_layer = nn.Linear(self.hidden_dim, n_features)

    def forward(self, x):
        batch_size, seq_len, _ = x.shape

        _, (hidden, cell) = self.encoder(x)

        decoder_input = hidden[-1].unsqueeze(1).repeat(1, seq_len, 1)

        decoder_output, _ = self.decoder(decoder_input, (hidden, cell))

        reconstruction = self.output_layer(decoder_output)

        return reconstruction


def create_sequences(data: np.ndarray, seq_len: int = None) -> np.ndarray:
    seq_len = seq_len or LSTM_SEQUENCE_LEN
    sequences = []

    for i in range(len(data) - seq_len + 1):
        sequences.append(data[i : i + seq_len])

    return np.array(sequences)


def compute_reconstruction_error(model: LSTMAutoencoder, sequences: torch.Tensor) -> np.ndarray:
    model.eval()
    with torch.no_grad():
        reconstructed = model(sequences)
        errors = ((sequences - reconstructed) ** 2).mean(dim=(1, 2))

    return errors.numpy()


def train_lstm_autoencoder(
    normal_data: np.ndarray,
    epochs: int = 50,
    lr: float = 1e-3,
    batch_size: int = 32,
    seq_len: int = None,
    save_path: str = None,
  ) -> LSTMAutoencoder:
    seq_len = seq_len or LSTM_SEQUENCE_LEN
    save_path = save_path or LSTM_MODEL_PATH

    sequences = create_sequences(normal_data, seq_len)
    print(f"Training LSTM on {len(sequences)} sequences, shape: {sequences.shape}")

    tensor_data = torch.FloatTensor(sequences)
    dataset = torch.utils.data.TensorDataset(tensor_data)
    dataloader = torch.utils.data.DataLoader(dataset, batch_size=batch_size, shuffle=True)

    n_features = normal_data.shape[1]
    model = LSTMAutoencoder(n_features)

    optimizer = torch.optim.Adam(model.parameters(), lr=lr)
    criterion = nn.MSELoss()

    model.train()
    for epoch in range(epochs):
        total_loss = 0
        for (batch,) in dataloader:
            optimizer.zero_grad()
            output = model(batch)
            loss = criterion(output, batch)
            loss.backward()
            optimizer.step()
            total_loss += loss.item()

        avg_loss = total_loss / len(dataloader)
        if (epoch + 1) % 10 == 0 or epoch == 0:
            print(f"  Epoch {epoch + 1}/{epochs} - Loss: {avg_loss:.6f}")

    torch.save({
        "model_state_dict": model.state_dict(),
        "n_features": n_features,
        "hidden_dim": model.hidden_dim,
        "num_layers": model.num_layers,
        "seq_len": seq_len,
    }, save_path)
    print(f"LSTM Autoencoder saved to {save_path}")

    return model


def load_lstm_model(path: str = None) -> tuple:
    path = path or LSTM_MODEL_PATH

    checkpoint = torch.load(path, map_location="cpu", weights_only=False)

    model = LSTMAutoencoder(
        n_features=checkpoint["n_features"],
        hidden_dim=checkpoint["hidden_dim"],
        num_layers=checkpoint["num_layers"],
    )
    model.load_state_dict(checkpoint["model_state_dict"])
    model.eval()

    return model, checkpoint["seq_len"]


if __name__ == "__main__":
    print("Testing LSTM Autoencoder...")
    n_features = 10
    model = LSTMAutoencoder(n_features, hidden_dim=32, num_layers=2)

    x = torch.randn(4, 20, n_features)
    output = model(x)
    print(f"Input shape:  {x.shape}")
    print(f"Output shape: {output.shape}")
    print(f"Reconstruction error: {((x - output) ** 2).mean().item():.4f}")
