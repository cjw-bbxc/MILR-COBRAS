:- dynamic must_link/2.
:- dynamic cannot_link/2.


symmetrical_must_link(X, Y) :-
    must_link(X, Y);
    must_link(Y, X).

symmetrical_cannot_link(X, Y) :-
    cannot_link(X, Y);
    cannot_link(Y, X).


transitive_must_link(X, Y) :-
    bidirectional_must_link(X, Y).
transitive_symmetrical_must_link(X, Y) :-
    bidirectional_must_link(X, Z),
    bidirectional_must_link(Z, Y).


valid_must_link(X, Y) :-
    managed_transitive_must_link(X, Y, []),
    \+ bidirectional_cannot_link(X, Y).



conflict(X, Y) :-
    managed_transitive_must_link(X, Y, []),
    bidirectional_cannot_link(X, Y).


bidirectional_must_link(X, Y) :-
    must_link(X, Y);
    must_link(Y, X).

bidirectional_cannot_link(X, Y) :-
    cannot_link(X, Y);
    cannot_link(Y, X).

managed_transitive_must_link(X, Y, Path) :-
    bidirectional_must_link(X, Y),
    \+ memberchk(Y, Path).

managed_transitive_must_link(X, Y, Path) :-
    bidirectional_must_link(X, Z),
    \+ memberchk(Z, Path),
    managed_transitive_must_link(Z, Y, [X|Path]).


must_link(X, Y) :-
    size(X, SZ), size(Y, SZ),
    shape(X, SH), shape(Y, SH),
    density(X, D), density(Y, D),
    boundary(X, B), boundary(Y, B),
    texture(X, T), texture(Y, T).

cannot_link(X, Y) :-
    size(X, SZ1), size(Y, SZ2), abs(SZ1 - SZ2) > 1000;
    shape(X, SH1), shape(Y, SH2), SH1 \= SH2;
    density(X, D1), density(Y, D2), abs(D1 - D2) > 0.2;
    boundary(X, B1), boundary(Y, B2), B1 \= B2;
    texture(X, T1), texture(Y, T2), T1 \= T2.

is_tumor(X) :-
    density(X, high_density),
    shape(X, irregular),
    boundary(X, unclear_boundary).

is_cyst(X) :-
    density(X, low_density),
    shape(X, round),
    boundary(X, clear_boundary).

is_calcification(X) :-
    density(X, very_high_density),
    shape(X, round),
    boundary(X, clear_boundary).

is_hemorrhage(X) :-
    density(X, medium_density),
    shape(X, irregular),
    boundary(X, unclear_boundary).

is_inflammation(X) :-
    density(X, medium_density),
    shape(X, irregular),
    boundary(X, unclear_boundary).

