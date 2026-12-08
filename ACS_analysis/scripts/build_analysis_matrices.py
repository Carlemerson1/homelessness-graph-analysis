import pandas as pd
import numpy as np
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.manifold import _utils # These two dependencies are required
from scipy.spatial.distance import squareform
from _t_sne import mod_TSNE

MACHINE_EPSILON = np.finfo(np.double).eps

def build_feature_matrix(year:int=2019, 
                         to_drop:list=["MedBurden80Pctile", 
                                       "MedBurdenFedPoor", 
                                       "MedCtPerBedPoor"]):
    read = lambda f: pd.read_csv(f, dtype={"FULLFIP": str}, index_col="FULLFIP")
    analyses_1 = read(f"cost_burden_vectors_{year}.csv")
    analyses_2 = read(f"analyses_2_features_{year}.csv")
    analyses_4 = read(f"analyses_4_features_{year}.csv")

    data_matrix = analyses_1.join([analyses_2, analyses_4],
                                  how='left').reset_index()
    # drop if no identified county (IPUMS COUNTYFIP = 0)
    data_matrix = data_matrix[~data_matrix.FULLFIP.str.endswith("000")]
    
    # Carl: add DTGFI for this year
    dtgfi = pd.read_csv("../../data/features/dtgfi_county_year.csv", dtype={"FULLFIP": str})
    data_matrix = data_matrix.merge(dtgfi.loc[dtgfi.year == year, ["FULLFIP", "DTGFI"]], on="FULLFIP", how="inner")

    # drop features we don't plan on using
    data_matrix.drop(to_drop, axis=1, inplace=True)
    
    return data_matrix

def n_intersect(array_list:list):
    n_intersect_array = array_list[0]
    
    for idx in range(1, len(array_list)):
        array_idx = array_list[idx]
        n_intersect_array = np.intersect1d(n_intersect_array, array_idx)
            
    return n_intersect_array

def trim_counties(data_dict:dict, fips_arrays:list):
    # check what counties appear across all datasets
    shared_FIPS = n_intersect(fips_arrays)
    
    # trim each dataset to only inlcude the shared counties
    for year_key in data_dict.keys(): 
        dm = data_dict[year_key]
        dm = dm[ dm.FULLFIP.isin(shared_FIPS) ].set_index("FULLFIP").sort_index()
        data_dict[year_key] = dm
    
    return data_dict

def normalize_features(data_dict:dict):
    min_year = list(data_dict.keys())[0]
    min_year_dm = data_dict[min_year]
    
    norm_max = min_year_dm.max()
    norm_min = min_year_dm.min()
    
    for year_key in data_dict.keys():
        dm = data_dict[year_key]
        dm = ( dm - norm_min ) / ( norm_max - norm_min )
        data_dict[year_key] = dm
        
    return data_dict

def seq_diff_vectors(data_dict:dict):
    year_list = list( data_dict.keys() )
    num_years = len(year_list)
    diff_matrices = {}
    
    for year_idx in range(1, num_years):
        later_year = year_list[year_idx]
        prior_year = year_list[year_idx - 1]
        
        diff_matrix = data_dict[later_year] - data_dict[prior_year]
        diff_matrices[later_year] = diff_matrix
        
    return diff_matrices

def seq_cos_sim(diff_matrices:dict):
    sim_matrices = {}
    for year_key in diff_matrices.keys():
        diff_matrix = diff_matrices[year_key]
        
        sim_matrix = cosine_similarity(diff_matrix)
        sim_matrices[year_key] = sim_matrix
        
    return sim_matrices

def mean_cos_sim(sim_matrices:dict):
    year_keys = list( sim_matrices.keys() )
    num_diffs = len(year_keys)
    first_key = year_keys[0]
    sum_sim = sim_matrices[first_key].copy()
    
    for year_key in year_keys[1:]:
        sum_sim += sim_matrices[year_key]
        
    mean_sim = sum_sim / num_diffs
    
    return mean_sim

def build_mean_sim_matrix(year_list:list=[2019,2020,2021,
                                          2022,2023,2024],
                          to_drop:list=["MedBurden80Pctile", 
                                        "MedBurdenFedPoor"]):
    data_dict = {}
    fips_arrays = []
    for year in year_list:
        # build and store feature matrix
        dm = build_feature_matrix(year=year, to_drop=to_drop)
        data_dict[year] = dm
        
        # track county FIPS codes in dataset
        dm_fips = dm.FULLFIP.values
        fips_arrays.append(dm_fips)
    
    # trim counties to shared FIPS codes
    data_dict = trim_counties(data_dict, fips_arrays)
    # normalize features across datasets
    data_dict = normalize_features(data_dict)
    # compute difference vectors
    diff_matrices = seq_diff_vectors(data_dict=data_dict)
    # compute pairwise cosine similarity of county difference vectors
    sim_matrices = seq_cos_sim(diff_matrices=diff_matrices)
    
    # save intermediate matrices in dictionary
    int_mat_dict = {"data_dict": data_dict,
                    "diff_matrices": diff_matrices,
                    "sim_matrices": sim_matrices}
    
    # estimate mean pairwise cosine similarity across year transitions
    mean_sim = mean_cos_sim(sim_matrices=sim_matrices)
    # remove self loop
    np.fill_diagonal(mean_sim, 0)
    
    return int_mat_dict, mean_sim

def build_sim_dist_mats(sim_matrices:dict):
    # MACHINE_EPSILON = np.finfo(np.double).eps
    
    sim_dist_mats = sim_matrices.copy()
    sim_mat_keys = sim_dist_mats.keys()
    
    for key in sim_mat_keys:
        # convert to distance metric (>= 0, bigger => less similar)
        sim_dist_mats[key] = 1 - sim_dist_mats[key]
        # test for machine zero deviations from zero and set to 0
        m_zero_mask = (np.abs(sim_dist_mats[key]) > MACHINE_EPSILON).astype(int)
        sim_dist_mats[key] = sim_dist_mats[key] * m_zero_mask
    
    return sim_dist_mats

def _joint_probabilities(distance_matrix, desired_perplexity, verbose=3):
    """ FROM: scikit-learn / sklearn / manifold / _t_sne.py [line 35]
        * modified to take in distance matrices rather than 1D distance arrays
    
    Compute joint probabilities p_ij from distances.

    Parameters
    ----------
    distance_matrix : ndarray of shape (n_samples, n_samples)

    desired_perplexity : float
        Desired perplexity of the joint probability distributions.

    verbose : int
        Verbosity level.

    Returns
    -------
    P : ndarray of shape (n_samples * (n_samples-1) / 2,)
        Condensed joint probability matrix.
    """

    """
    Convert pairwise distance matrix to (n_samples * (n_samples-1) / 2,) array
        Distances of samples are stored as condensed matrices, i.e.
        we omit the diagonal and duplicate entries and store everything
        in a one-dimensional array.
    """
    #upper_tri_idx = np.triu_indices(distance_matrix.shape[0], 1)
    #distances = distance_matrix[upper_tri_idx]
    #print(distances.shape)
    distances = distance_matrix.astype(np.float32, copy=False)
    # Compute conditional probabilities such that they approximately match
        # the desired perplexity
    conditional_P = _utils._binary_search_perplexity(
        distances, desired_perplexity, verbose
    )
    P = conditional_P + conditional_P.T
    sum_P = np.maximum(np.sum(P), MACHINE_EPSILON)
    P = np.maximum(squareform(P) / sum_P, MACHINE_EPSILON)
    
    return P

def comp_mean_P(sim_dist_mats, desired_perplexity, verbose):
    dist_mat_keys = list(sim_dist_mats.keys())
    n_mats = len(dist_mat_keys)
    initial_P = _joint_probabilities(sim_dist_mats[dist_mat_keys[0]], desired_perplexity, verbose)
    
    for key in dist_mat_keys[1:]:
        new_P = _joint_probabilities(sim_dist_mats[key], desired_perplexity, verbose)
        initial_P += new_P
        
    mean_P = initial_P / n_mats
    
    return mean_P

"""
FIRST: What vectors are we embedding?

Take in similarity matrices and:
1) Create distance matrices
2) Estimate mean P-matrix
3) Apply t-SNE and provide embedding
"""

def diff_tsne(sim_matrices:np.array,
              n_components:int=3,
              perplexity:int=5,
              verbose:int=3):
    """
    Generate t-SNE embeddings from estimated using joint distribution P-matrix 
        from year-to-year difference similarity matrices.
        
    Parameters
    ----------
    sim_matrices : dictionary of np arrays of shape (n_samples, n_samples) 
        Each dictionary item is square matrix where each entry is cosine similarity 
        between CoC measure difference vectors. Each year transition is a new matrix
        indexed in the dictionary by the later year.
        
    n_components : int
        Dimensionality of t-SNE embeddings (either 2 or 3).

    perplexity : float
        Desired perplexity of the joint probability distributions.

    verbose : int
        Verbosity level.

    Returns
    -------
    X_embedded : ndarray of shape (n_samples, n_components)
        t-SNE embedding of the training data in low-dimensional space.
    """
    
    # get number of samples from one of the similarity matrices
    init_key = list(sim_matrices.keys())[0]
    n_samples = sim_matrices[init_key].shape[0]
    
    # convert cosine similarity matrices to pseudo-distance metric matrices
        # 1 - cos_sim is wakly poisitive metric where smaller implies more similar
    sim_dist_mats = build_sim_dist_mats(sim_matrices)
    
    # compute mean joint probabilities P matrix across similarity matrices
    mean_P = comp_mean_P(sim_dist_mats, desired_perplexity=perplexity, verbose=verbose)
    
    # train embedding space using mean joint probabilities P matrix
    X_embedded = mod_TSNE(n_components=n_components, 
                          learning_rate='auto',
                          init="random",
                          method = "exact",
                          perplexity=perplexity).fit_transform(None, P=mean_P,
                                                               n_samples=n_samples)
    return X_embedded

if __name__ == "__main__":
    import os
    out_dir = "../matrices" # -> ACS_analysis/matrices/
    os.makedirs(out_dir, exist_ok=True)

    int_mat_dict, mean_sim = build_mean_sim_matrix()
    fips = int_mat_dict["data_dict"][2019].index # row/column order of the matrix

    np.save(f"{out_dir}/mean_cos_sim.npy", mean_sim)
    pd.Series(fips, name="FULLFIP").to_csv(f"{out_dir}/mean_cos_sim_fips.csv", index=False)
    pd.concat(int_mat_dict["diff_matrices"], names=["year"]).to_csv(f"{out_dir}/diff_vectors.csv")
    
    # 3d tSNE embedding of counties
    np.random.seed(521)
    X_emb = diff_tsne(int_mat_dict["sim_matrices"], n_components=3, perplexity=30, verbose=0)
    pd.DataFrame(X_emb, index=fips, columns=["tsne1", "tsne2", "tsne3"]).to_csv(f"{out_dir}/tsne_3d.csv")



    # TRYING SOMETHING ELSE!! YtY changes in ACS estimates is EXTREMELY noisy, tsne is a uniform ball. 
    # spectrum has no clear gap. Basically very little structure
    # trying net 2019 -> 2024 change: one change vector per county (averages out year-to-year ACS sampling noise)
    net = int_mat_dict["data_dict"][2024] - int_mat_dict["data_dict"][2019]
    net_sim = cosine_similarity(net.values)
    np.fill_diagonal(net_sim, 0)
    np.save(f"{out_dir}/net_cos_sim.npy", net_sim)
    np.random.seed(521)
    X_net = diff_tsne({2024: net_sim}, n_components=3, perplexity=30, verbose=0)
    pd.DataFrame(X_net, index=fips, columns=["tsne1", "tsne2", "tsne3"]).to_csv(f"{out_dir}/tsne_net_3d.csv")

    print(f"Saved {mean_sim.shape[0]} x {mean_sim.shape[1]} matrices and t-SNE embeddings to {out_dir}/")

    ### TO RUN THIS FILE:
    # copy and paste the lines below into terminal

    # cd ACS_Analysis/features
    
    # python ../scripts/build_analysis_matrices.py