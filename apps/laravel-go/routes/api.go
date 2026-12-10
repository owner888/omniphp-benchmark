package routes

import (
	"fmt"
	"math"
	"strconv"

	"go.laravel.com/config"
	"go.laravel.com/db"
	"go.laravel.com/routing"
	"go.laravel.com/web"
)

type BenchItem struct {
	ID     int      `json:"id"`
	Title  string   `json:"title"`
	Price  float64  `json:"price"`
	Active bool     `json:"active"`
	Tags   []string `json:"tags"`
}

type BenchUser struct {
	ID    int64  `json:"id"`
	Name  string `json:"name"`
	Email string `json:"email"`
	Score int32  `json:"score"`
}

func API(route *routing.Router, cfg *config.Config) {
	route.Get("/ping", ping)
	route.Get("/json", jsonPayload)
	route.Get("/db/users/{id}", dbUserShow)
	route.Get("/db/users", dbUserList)
	route.Get("/io/sleep", ioSleep)
}

func ping(*web.Request) *web.Response {
	return web.JSON(map[string]any{
		"ok":        true,
		"framework": "laravel-go",
	})
}

func jsonPayload(*web.Request) *web.Response {
	items := make([]BenchItem, 20)
	for i := 1; i <= 20; i++ {
		items[i-1] = BenchItem{
			ID:     i,
			Title:  fmt.Sprintf("Benchmark Item #%d", i),
			Price:  math.Round(float64(i)*19.95*100) / 100,
			Active: i%2 == 0,
			Tags:   []string{"perf", "api", fmt.Sprintf("v%d", i%5)},
		}
	}
	return web.JSON(map[string]any{
		"framework": "laravel-go",
		"count":     len(items),
		"items":     items,
	})
}

func dbUserShow(r *web.Request) *web.Response {
	id, err := r.PathInt("id")
	if err != nil {
		return web.Fail(err)
	}
	user, err := db.Table("bench_users").
		Select("id", "name", "email", "score").
		Find[BenchUser](r, id)
	if err != nil {
		return web.Fail(err)
	}
	return web.JSON(map[string]any{
		"framework": "laravel-go",
		"user":      user,
	})
}

func dbUserList(r *web.Request) *web.Response {
	limit := 20
	if raw := r.URL.Query().Get("limit"); raw != "" {
		if parsed, err := strconv.Atoi(raw); err == nil {
			limit = parsed
		}
	}
	if limit < 1 {
		limit = 1
	} else if limit > 100 {
		limit = 100
	}

	users, err := db.Table("bench_users").
		Select("id", "name", "email", "score").
		OrderBy("id").
		Limit(limit).
		Get[BenchUser](r)
	if err != nil {
		return web.Fail(err)
	}
	return web.JSON(map[string]any{
		"framework": "laravel-go",
		"count":     len(users),
		"users":     users,
	})
}

func ioSleep(r *web.Request) *web.Response {
	if _, err := db.Exec(r, "SELECT pg_sleep(0.01)"); err != nil {
		return web.Fail(err)
	}
	return web.JSON(map[string]any{
		"ok":        true,
		"framework": "laravel-go",
		"sleep_ms":  10,
	})
}
