"""Data Splitting and Validation Framework for Leakage-Free Agricultural Modeling."""

from dataclasses import dataclass
from typing import Generator, List, Tuple
import numpy as np
import pandas as pd
from sklearn.model_selection import GroupKFold, train_test_split


@dataclass
class ChronologicalDataSplits:
    train: pd.DataFrame
    calibration: pd.DataFrame
    test: pd.DataFrame
    train_years: Tuple[int, int]
    calib_years: Tuple[int, int]
    test_years: Tuple[int, int]


class AgriculturalSplitter:
    """Provides rigorous chronological, spatial, and baseline splitting strategies."""

    @staticmethod
    def chronological_split(
        df: pd.DataFrame,
        train_end_year: int = 2010,
        calib_end_year: int = 2012,
        year_col: str = "Crop_Year",
    ) -> ChronologicalDataSplits:
        """Splits time series data strictly forward in time to prevent temporal leakage."""
        train_df = df[df[year_col] <= train_end_year].copy()
        calib_df = df[
            (df[year_col] > train_end_year) & (df[year_col] <= calib_end_year)
        ].copy()
        test_df = df[df[year_col] > calib_end_year].copy()

        return ChronologicalDataSplits(
            train=train_df.reset_index(drop=True),
            calibration=calib_df.reset_index(drop=True),
            test=test_df.reset_index(drop=True),
            train_years=(int(df[year_col].min()), train_end_year),
            calib_years=(train_end_year + 1, calib_end_year),
            test_years=(calib_end_year + 1, int(df[year_col].max())),
        )

    @staticmethod
    def spatial_kfold_split(
        df: pd.DataFrame,
        district_col: str = "District_Name",
        n_splits: int = 5,
        random_state: int = 42,
    ) -> Generator[Tuple[pd.DataFrame, pd.DataFrame], None, None]:
        """Leave-District-Out spatial cross-validation to assess geographical transferability."""
        gkf = GroupKFold(n_splits=n_splits)
        groups = df[district_col].values

        for train_idx, test_idx in gkf.split(df, groups=groups):
            yield df.iloc[train_idx].reset_index(drop=True), df.iloc[test_idx].reset_index(drop=True)

    @staticmethod
    def random_stratified_split(
        df: pd.DataFrame,
        target_col: str,
        test_size: float = 0.20,
        random_state: int = 42,
    ) -> Tuple[pd.DataFrame, pd.DataFrame]:
        """Random 80/20 train/test split for baseline reference comparison."""
        train_df, test_df = train_test_split(
            df,
            test_size=test_size,
            random_state=random_state,
            stratify=df[target_col] if target_col in df.columns else None,
        )
        return train_df.reset_index(drop=True), test_df.reset_index(drop=True)
