import numpy as np
from torch import nn

def softmax(x):
    # Handle both 1D and 2D (batched) inputs
    if x.ndim == 1:
        exp_x = np.exp(x - np.max(x))
        return exp_x / np.sum(exp_x)
    else:
        exp_x = np.exp(x - np.max(x, axis=1, keepdims=True))
        return exp_x / np.sum(exp_x, axis=1, keepdims=True)

def sigmoid(x):
    x = np.clip(x, -500, 500)
    return 1 / (1 + np.exp(-x))

def CE_Loss(y, a):
    # Cross-entropy loss for one-hot encoded labels
    return -np.sum(y * np.log(a + 1e-10))

def accuracy(targets, preds):
    #Giving a number for the accuracy to the model's predictions
    return np.mean(preds == targets)

class GalNN(nn.Module):
    def __init__(self, num_features, hidden_dim, num_classes, random_seed = 457):

        super().__init__()

        self.num_classes = num_classes

        #Hidden layer weights
        rng = np.random.default_rng(random_seed)
        self.W_hidden = 1 / np.sqrt(num_features) * rng.normal(loc = 0.0, scale = 1.0, size = (hidden_dim, num_features))
        self.b_hidden = np.zeros(hidden_dim)


        #Output weights
        self.W_out = 1 / np.sqrt(hidden_dim) * rng.normal(loc = 0.0, scale = 1.0, size = (num_classes, hidden_dim))
        self.b_out = np.zeros(num_classes)

        #Samples weights of each node-node connection from the standard normal. Hidden layer learns intermediate
        #features of the image (edges, curves, etc.), where outputs map to predictions. Using the Galaxy10 dataset,
        #num_features = 3 * 256^2 (256x256 images in rgb), and num_classes = 10 corresponding to the 10 classes already
        #defined.

    def forward(self, x):
        #Forward propagation controls how data passes through each layer of the neural network. Follows the form
        #Z = W*X + b where W is the weight matrix, b is the bias matrix, and X is the input vector (values of the input
        #or of the previous layer.

        #Flatten input: single image to 1D, batch to 2D (batch_size, features)
        if x.ndim > 2:
            x = x.reshape(x.shape[0], -1)  # Batch: (N, H, W, C) -> (N, features)
        elif x.ndim == 3:
            x = x.flatten()  # Single image: (H, W, C) -> (features,)

        #Hidden layer forward propagation
        # x @ W.T works for both (features,) and (batch, features)
        z_h = x @ self.W_hidden.T + self.b_hidden
        a_h = sigmoid(z_h)

        #Output layer forward propagation
        z_o = a_h @ self.W_out.T + self.b_out
        a_o = softmax(z_o)

        return a_h, a_o

    def back(self, x, a_h, a_out, y):

        #Flatten input to match forward pass
        if x.ndim > 2:
            x = x.reshape(x.shape[0], -1)  # Batch
        elif x.ndim == 3:
            x = x.flatten()  # Single image

        # Handle both single sample and batch
        if a_out.ndim == 1:
            # Single sample (original behavior)
            delta_out = a_out - y

            grad_W_out = np.outer(delta_out, a_h)
            grad_b_out = delta_out

            error_hidden = self.W_out.T @ delta_out
            delta_hidden = error_hidden * a_h * (1 - a_h)

            grad_W_hidden = np.outer(delta_hidden, x)
            grad_b_hidden = delta_hidden
        else:
            # Batch: average gradients over all samples
            batch_size = a_out.shape[0]
            delta_out = a_out - y  # (batch, num_classes)

            grad_W_out = (delta_out.T @ a_h) / batch_size  # (num_classes, hidden)
            grad_b_out = np.mean(delta_out, axis=0)  # (num_classes,)

            error_hidden = delta_out @ self.W_out  # (batch, hidden)
            delta_hidden = error_hidden * a_h * (1 - a_h)  # (batch, hidden)

            grad_W_hidden = (delta_hidden.T @ x) / batch_size  # (hidden, features)
            grad_b_hidden = np.mean(delta_hidden, axis=0)  # (hidden,)

        return grad_W_hidden, grad_b_hidden, grad_W_out, grad_b_out

    def update(self, grads, learn_rate):
        grad_W_hidden, grad_b_hidden, grad_W_out, grad_b_out = grads

        self.W_hidden -= learn_rate * grad_W_hidden
        self.b_hidden -= learn_rate * grad_b_hidden
        self.W_out -= learn_rate * grad_W_out
        self.b_out -= learn_rate * grad_b_out