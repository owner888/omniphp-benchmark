package main

import (
	"context"
	"log"
	"net/http"
	"os"
	"os/signal"
	"syscall"
	"time"

	"app/routes"
	laravel "go.laravel.com"
	"go.laravel.com/db"
	"go.laravel.com/db/postgres"
)

func main() {
	opts := laravel.Options{
		Routes:  laravel.Routes{API: routes.API, Health: "/up"},
		Drivers: []db.Driver{postgres.Driver},
	}

	if os.Getenv("BENCH_HTTP2") != "1" {
		laravel.Run(opts)
		return
	}

	// Laravel Go's built-in CLI listener serves HTTP/1.1 only; expose the same
	// application handler over Go's native HTTP/1.1 + h2c server when BENCH_HTTP2=1.
	app, err := laravel.New(opts)
	if err != nil {
		log.Fatal(err)
	}
	defer app.Close()

	port := os.Getenv("BENCH_PORT")
	if port == "" {
		port = "18082"
	}

	protocols := new(http.Protocols)
	protocols.SetHTTP1(true)
	protocols.SetUnencryptedHTTP2(true)

	srv := &http.Server{
		Addr:              "127.0.0.1:" + port,
		Handler:           app,
		Protocols:         protocols,
		ReadHeaderTimeout: 10 * time.Second,
		IdleTimeout:       2 * time.Minute,
	}

	ctx, stop := signal.NotifyContext(context.Background(), os.Interrupt, syscall.SIGTERM)
	defer stop()

	go func() {
		<-ctx.Done()
		deadline, cancel := context.WithTimeout(context.Background(), 5*time.Second)
		defer cancel()
		_ = srv.Shutdown(deadline)
	}()

	if err := srv.ListenAndServe(); err != nil && err != http.ErrServerClosed {
		log.Fatal(err)
	}
}
