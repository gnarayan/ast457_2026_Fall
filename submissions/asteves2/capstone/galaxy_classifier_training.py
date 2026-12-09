import numpy as np
from torch import nn
from galaxy_classifier_models import *

def downsample(batchsize, images, factor = 4):
    #downsampling is required because images are far too large to deal with at their current size,
    # ~196000 inputs requiring ~28GB RAM
    n, h, w, c = images.shape

    images = images.reshape(n, h // factor, factor,
                            w // factor, factor, c)

    return np.float32(images.mean(axis = (2, 4)))

def augment(X_batch, rng):
    '''
    Galaxies have no defined orientation, so any orientation can artificially increase the size of the training set.
    This process was used to win a 2014 Kaggle competition for Galaxy Zoo published by Dieleman, Willett, and Dambre
    in 2015. Each image is randomly rotated by a multiple of 90 degrees and or flipped.

    params:
    X_batch: training data
    rng: random number
    '''
    X_aug = X_batch.copy()
    n = len(X_aug)

    k = rng.integers(0, 4, size = n)
    for turns in range(1, 4):
        mask = (k == turns)
        X_aug[mask] = np.rot90(X_aug[mask], k = turns, axes = (1, 2))

    #Randomly flipping half of all images
    flip = rng.random(n) < 0.5
    X_aug[flip] = X_aug[flip][:, :, :: -1, :]

    return X_aug

def train(model, X_train, y_train, X_val, y_val, lr, epochs, lam, loss_limit, seed = 457, batch_size = 32):
    '''
    parameters:
        model: model to be trained
        X_train: training data
        X_val: validation data
        y_train: training labels
        y_test: testing data
        lr: learning rate
        epochs: number of epochs to iterate over
        lam: penalty parameter for large rate, float 0-1
        batch_size: number of images per training batch
    '''

    dict = {'train_loss': [], 'train_acc': [], 'val_loss': [], 'val_acc': []}
    best_val_loss = np.inf
    best_weights = None
    rng = np.random.default_rng(457)
    n_train = len(X_train)

    rng = np.random.default_rng(seed)

    #If validation loss does not improve in ~10 epochs, exit loop and save weights that that epoch
    epochs_no_improvement = 0    #counter for number of epochs without improved loss
    best_epoch = 0

    for epoch in range(epochs):

        # Shuffle training data
        perm = rng.permutation(n_train)
        X_train_shuf = X_train[perm]
        y_train_shuf = y_train[perm]

        # Training in batches
        total_loss, correct = 0, 0
        for i in range(0, n_train, batch_size):
            X_batch = X_train_shuf[i : i + batch_size]
            y_batch = y_train_shuf[i : i + batch_size]

            X_batch = augment(X_batch, rng)

            a_h, a_o = model.forward(X_batch)
            total_loss += CE_Loss(y_batch, a_o)
            correct += np.sum(np.argmax(a_o, axis=1) == np.argmax(y_batch, axis=1))

            #Updating weights with the penalty term lambda
            grads = model.back(X_batch, a_h, a_o, y_batch)
            grad_W_hidden, grad_b_hidden, grad_W_out, grad_b_out = grads
            grad_W_hidden = grad_W_hidden + lam * model.W_hidden
            grad_W_out = grad_W_out + lam * model.W_out

            model.update((grad_W_hidden, grad_b_hidden, grad_W_out, grad_b_out), lr)

        dict['train_loss'].append(total_loss / n_train)
        dict['train_acc'].append(correct / n_train)

        # Validation (can process all at once since no gradients needed)
        a_h_val, a_o_val = model.forward(X_val)
        val_loss = CE_Loss(y_val, a_o_val)
        val_correct = np.sum(np.argmax(a_o_val, axis=1) == np.argmax(y_val, axis=1))

        dict['val_loss'].append(val_loss / len(X_val))
        dict['val_acc'].append(val_correct / len(X_val))

        if dict['val_loss'][-1] < best_val_loss:
            best_val_loss = dict['val_loss'][-1]
            best_weights = (model.W_hidden.copy(), model.b_hidden.copy(),
                            model.W_out.copy(), model.b_out.copy())
            best_epoch = epoch
            epochs_no_improvement = 0

        else:
            epochs_no_improvement += 1

        if epochs_no_improvement == loss_limit:
            break

    return dict, best_weights, best_epoch